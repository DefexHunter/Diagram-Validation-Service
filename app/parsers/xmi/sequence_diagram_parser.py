# app/parsers/xmi/sequence_diagram_parser.py

import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType,
    ActivationBox, Note
)


class XMISequenceDiagramParser(AbstractDiagramParser):
    """
    Parser for XMI 2.x sequence diagrams (UML 2.x)

    Supports XMI exports from UML tools for interaction diagrams
    """

    def __init__(self):
        """Initialize XMI sequence diagram parser"""
        self.id_to_element = {}
        self.parent_map = {}
        self.lifeline_to_name = {}  # Map lifeline IDs to participant names

    def parse(self, content: str) -> SequenceDiagram:
        """
        Parse XMI sequence diagram content

        Args:
            content: XMI file content as string

        Returns:
            SequenceDiagram object with participants and messages
        """
        try:
            root = ET.fromstring(content)

            # Build maps
            self.parent_map = {c: p for p in root.iter() for c in p}
            self._build_id_cache(root)

            # Parse participants (lifelines)
            participants = self._parse_participants(root)

            # Parse messages
            messages = self._parse_messages(root)

            # Parse activations
            activations = self._parse_activations(root)

            # Parse notes (comments)
            notes = self._parse_notes(root)

            return SequenceDiagram(
                name=self._extract_diagram_name(root),
                participants=participants,
                messages=messages,
                activations=activations,
                notes=notes
            )

        except ET.ParseError as e:
            raise ValueError(f"Failed to parse XMI sequence diagram: Invalid XML - {str(e)}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse XMI sequence diagram: {str(e)}")

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        return diagram_type.lower() in ["sequence", "interaction"]

    def _build_id_cache(self, root: ET.Element):
        """Build cache of all elements with IDs"""
        for elem in root.iter():
            elem_id = None
            for attr in elem.attrib:
                if 'id' in attr.lower():
                    elem_id = elem.get(attr)
                    break

            if elem_id:
                self.id_to_element[elem_id] = elem

    def _extract_diagram_name(self, root: ET.Element) -> str:
        """Extract diagram name"""
        # Look for Interaction or Collaboration element
        for elem in root.iter():
            tag_lower = elem.tag.lower()
            if 'interaction' in tag_lower or 'collaboration' in tag_lower:
                name = elem.get('name')
                if name:
                    return name

        return root.get('name', 'xmi_sequence_diagram')

    def _parse_participants(self, root: ET.Element) -> List[Participant]:
        """Parse lifelines as participants"""
        participants = []

        for elem in root.iter():
            tag_lower = elem.tag.lower()

            # Look for lifeline elements
            if 'lifeline' in tag_lower:
                name = elem.get('name')
                if not name:
                    continue

                # Get lifeline ID for message mapping
                lifeline_id = None
                for attr in elem.attrib:
                    if 'id' in attr.lower():
                        lifeline_id = elem.get(attr)
                        break

                if lifeline_id:
                    self.lifeline_to_name[lifeline_id] = name

                # Determine stereotype (actor vs participant)
                stereotype = self._get_lifeline_stereotype(elem)

                participant = Participant(
                    name=name,
                    stereotype=stereotype
                )
                participants.append(participant)

        return participants

    def _get_lifeline_stereotype(self, lifeline_elem: ET.Element) -> str:
        """Determine if lifeline represents an actor or participant"""
        # Check if represents attribute points to an Actor
        represents = lifeline_elem.get('represents')
        if represents and represents in self.id_to_element:
            represents_elem = self.id_to_element[represents]

            # Check xmi:type
            for attr_name, attr_value in represents_elem.attrib.items():
                if 'type' in attr_name.lower():
                    if 'Actor' in attr_value:
                        return 'actor'

        return 'participant'

    def _parse_messages(self, root: ET.Element) -> List[Message]:
        """Parse messages between lifelines"""
        messages = []
        sequence_num = 1

        for elem in root.iter():
            tag_lower = elem.tag.lower()

            # Look for Message elements
            if 'message' in tag_lower and 'packagedelement' not in tag_lower:
                message = self._parse_message(elem, sequence_num)
                if message:
                    messages.append(message)
                    sequence_num += 1

        return messages

    def _parse_message(self, msg_elem: ET.Element, seq_num: int) -> Optional[Message]:
        """Parse a single message element"""
        name = msg_elem.get('name', '')

        # Get send and receive events
        send_event = msg_elem.get('sendEvent')
        receive_event = msg_elem.get('receiveEvent')

        if not (send_event and receive_event):
            return None

        # Find lifelines for send and receive events
        from_lifeline = self._find_lifeline_for_event(send_event)
        to_lifeline = self._find_lifeline_for_event(receive_event)

        if not (from_lifeline and to_lifeline):
            return None

        from_participant = self.lifeline_to_name.get(from_lifeline)
        to_participant = self.lifeline_to_name.get(to_lifeline)

        if not (from_participant and to_participant):
            return None

        # Determine message type
        message_type = self._determine_message_type(msg_elem)

        return Message(
            from_participant=from_participant,
            to_participant=to_participant,
            label=name,
            message_type=message_type,
            sequence_number=seq_num
        )

    def _find_lifeline_for_event(self, event_id: str) -> Optional[str]:
        """Find the lifeline associated with a message event"""
        if event_id not in self.id_to_element:
            return None

        event_elem = self.id_to_element[event_id]

        # Get covered lifeline
        covered = event_elem.get('covered')
        if covered:
            return covered

        # Search for covered child element
        for child in event_elem:
            tag_lower = child.tag.lower()
            if 'covered' in tag_lower:
                return child.get('covered') or self._get_idref(child)

        return None

    def _determine_message_type(self, msg_elem: ET.Element) -> MessageType:
        """Determine message type from XMI attributes"""
        # Check messageSort attribute
        message_sort = msg_elem.get('messageSort', 'synchCall')

        mapping = {
            'synchCall': MessageType.SYNC,
            'asynchCall': MessageType.ASYNC,
            'asynchSignal': MessageType.ASYNC,
            'reply': MessageType.RETURN,
            'createMessage': MessageType.CREATE,
            'deleteMessage': MessageType.DESTROY,
        }

        return mapping.get(message_sort, MessageType.SYNC)

    def _parse_activations(self, root: ET.Element) -> List[ActivationBox]:
        """Parse execution specifications (activations)"""
        activations = []

        for elem in root.iter():
            tag_lower = elem.tag.lower()

            if 'executionspecification' in tag_lower or 'executionoccurrence' in tag_lower:
                activation = self._parse_activation(elem)
                if activation:
                    activations.append(activation)

        return activations

    def _parse_activation(self, exec_elem: ET.Element) -> Optional[ActivationBox]:
        """Parse a single activation/execution specification"""
        # Get covered lifeline
        covered = exec_elem.get('covered')
        if not covered:
            return None

        participant_name = self.lifeline_to_name.get(covered)
        if not participant_name:
            return None

        # Get start and finish
        start = exec_elem.get('start')
        finish = exec_elem.get('finish')

        # Use dummy line numbers if not available
        start_line = 0
        end_line = 1

        return ActivationBox(
            participant=participant_name,
            start_line=start_line,
            end_line=end_line
        )

    def _parse_notes(self, root: ET.Element) -> List[Note]:
        """Parse comments/notes"""
        notes = []

        for elem in root.iter():
            tag_lower = elem.tag.lower()

            if 'comment' in tag_lower:
                note = self._parse_note(elem)
                if note:
                    notes.append(note)

        return notes

    def _parse_note(self, comment_elem: ET.Element) -> Optional[Note]:
        """Parse a single comment as a note"""
        body = comment_elem.get('body')
        if not body:
            return None

        # Try to find annotated element
        annotated = comment_elem.get('annotatedElement')
        participant = None

        if annotated and annotated in self.lifeline_to_name:
            participant = self.lifeline_to_name[annotated]

        return Note(
            content=body,
            position='right',
            participant=participant
        )

    def _get_idref(self, elem: ET.Element) -> Optional[str]:
        """Get idref attribute from element"""
        for attr_name in elem.attrib:
            if 'idref' in attr_name.lower():
                return elem.get(attr_name)
        return None
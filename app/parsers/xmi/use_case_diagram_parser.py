"""
XMI Use Case Diagram Parser
Parses XMI-formatted UML Use Case Diagrams
"""
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Set
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    ActorType, RelationType, SystemBoundary
)


class XMIUseCaseDiagramParser(AbstractDiagramParser):
    """Parser for XMI-formatted UML Use Case Diagrams"""

    # XMI namespace mapping
    NAMESPACES = {
        'xmi': 'http://www.omg.org/XMI',
        'uml': 'http://www.eclipse.org/uml2/5.0.0/UML',
        'uml2': 'http://www.omg.org/uml2/2.0.0/UML'
    }

    def __init__(self):
        self.actors: List[Actor] = []
        self.use_cases: List[UseCase] = []
        self.relationships: List[UseCaseRelationship] = []
        self.system_boundaries: List[SystemBoundary] = []
        self.element_map: Dict[str, tuple] = {}  # id -> (name, type) mapping
        self.actor_ids: Set[str] = set()
        self.usecase_ids: Set[str] = set()

    def parse(self, content: str) -> UseCaseDiagram:
        """Parse XMI content and return UseCaseDiagram object"""
        try:
            # Reset state
            self._reset()

            # Parse XML
            root = ET.fromstring(content)

            # First pass: collect all elements and build ID map
            self._build_element_map(root)

            # Second pass: parse actors
            self._parse_actors(root)

            # Third pass: parse use cases
            self._parse_use_cases(root)

            # Fourth pass: parse system boundaries (packages)
            self._parse_system_boundaries(root)

            # Fifth pass: parse relationships
            self._parse_associations(root)
            self._parse_includes(root)
            self._parse_extends(root)
            self._parse_generalizations(root)

            # Extract diagram name
            diagram_name = self._extract_diagram_name(root)

            return UseCaseDiagram(
                name=diagram_name,
                actors=self.actors,
                use_cases=self.use_cases,
                relationships=self.relationships,
                system_boundaries=self.system_boundaries
            )

        except ET.ParseError as e:
            raise ValueError(f"Failed to parse XMI: Invalid XML syntax - {str(e)}")
        except Exception as e:
            raise ValueError(f"Failed to parse XMI use case diagram: {str(e)}")

    def _reset(self):
        """Reset parser state"""
        self.actors = []
        self.use_cases = []
        self.relationships = []
        self.system_boundaries = []
        self.element_map = {}
        self.actor_ids = set()
        self.usecase_ids = set()

    def _build_element_map(self, root: ET.Element):
        """Build a map of element IDs to (name, type) tuples"""
        # Iterate through all elements
        for elem in root.iter():
            elem_id = self._get_element_id(elem)
            if elem_id:
                name = elem.get('name', elem_id)
                elem_type = self._get_element_type(elem)
                self.element_map[elem_id] = (name, elem_type)

    def _get_element_type(self, elem: ET.Element) -> str:
        """Determine the type of an element"""
        # Check xmi:type attribute
        xmi_type = elem.get(f'{{{self.NAMESPACES["xmi"]}}}type')
        if xmi_type:
            return xmi_type.split(':')[-1]  # Get last part after colon

        # Check tag name
        tag = elem.tag
        if '}' in tag:
            return tag.split('}')[-1]  # Get local name without namespace
        return tag

    def _parse_actors(self, root: ET.Element):
        """Parse Actor elements"""
        # Find all packagedElement with type Actor
        for elem in root.iter():
            elem_type = self._get_element_type(elem)
            if elem_type == 'Actor':
                actor_id = self._get_element_id(elem)
                if actor_id and actor_id not in self.actor_ids:
                    actor = self._create_actor(elem)
                    if actor:
                        self.actors.append(actor)
                        self.actor_ids.add(actor_id)

    def _create_actor(self, elem: ET.Element) -> Optional[Actor]:
        """Create Actor object from XML element"""
        name = elem.get('name')
        if not name:
            return None

        actor_id = self._get_element_id(elem)

        # Determine actor type from stereotype
        actor_type = ActorType.HUMAN
        stereotype = elem.get('stereotype')

        # Check for stereotype attribute
        if stereotype and 'system' in stereotype.lower():
            actor_type = ActorType.SYSTEM

        # Check for stereotype in child elements
        for child in elem:
            if 'stereotype' in child.tag.lower():
                if 'system' in (child.text or '').lower():
                    actor_type = ActorType.SYSTEM
                if 'system' in (child.get('value', '')).lower():
                    actor_type = ActorType.SYSTEM

        # Check Extension elements
        for ext in elem.findall('.//{*}Extension'):
            for stereo in ext.iter():
                if stereo.text and 'system' in stereo.text.lower():
                    actor_type = ActorType.SYSTEM

        return Actor(
            name=name,
            actor_type=actor_type,
            stereotype=stereotype
        )

    def _parse_use_cases(self, root: ET.Element):
        """Parse UseCase elements"""
        for elem in root.iter():
            elem_type = self._get_element_type(elem)
            if elem_type == 'UseCase':
                uc_id = self._get_element_id(elem)
                if uc_id and uc_id not in self.usecase_ids:
                    use_case = self._create_use_case(elem)
                    if use_case:
                        self.use_cases.append(use_case)
                        self.usecase_ids.add(uc_id)

    def _create_use_case(self, elem: ET.Element) -> Optional[UseCase]:
        """Create UseCase object from XML element"""
        name = elem.get('name')
        if not name:
            return None

        description = elem.get('description')

        # Parse extension points if present
        extension_points = []
        for ext_point in elem.findall('.//{*}extensionPoint'):
            ext_name = ext_point.get('name')
            if ext_name:
                extension_points.append(ext_name)

        return UseCase(
            name=name,
            description=description,
            extension_points=extension_points
        )

    def _parse_system_boundaries(self, root: ET.Element):
        """Parse system boundaries (Package elements containing use cases)"""
        for elem in root.iter():
            elem_type = self._get_element_type(elem)
            if elem_type == 'Package':
                boundary = self._create_system_boundary(elem)
                if boundary:
                    self.system_boundaries.append(boundary)

    def _create_system_boundary(self, elem: ET.Element) -> Optional[SystemBoundary]:
        """Create SystemBoundary from Package element"""
        name = elem.get('name')
        if not name:
            return None

        # Find all use cases within this package
        use_case_names = []

        # Look for nested packagedElement with type UseCase
        for child in elem:
            child_type = self._get_element_type(child)
            if child_type == 'UseCase':
                uc_name = child.get('name')
                if uc_name:
                    use_case_names.append(uc_name)

        return SystemBoundary(
            name=name,
            use_cases=use_case_names
        )

    def _parse_associations(self, root: ET.Element):
        """Parse Association relationships (actor to use case)"""
        for elem in root.iter():
            elem_type = self._get_element_type(elem)
            if elem_type == 'Association':
                relationship = self._create_association(elem)
                if relationship:
                    self.relationships.append(relationship)

    def _create_association(self, elem: ET.Element) -> Optional[UseCaseRelationship]:
        """Create association relationship from Association element"""
        # Find all memberEnd and ownedEnd elements
        ends = []

        # Check for memberEnd with idref
        for member_end in elem.findall('.//{*}memberEnd'):
            idref = member_end.get(f'{{{self.NAMESPACES["xmi"]}}}idref')
            if not idref:
                idref = member_end.get('idref')
            if idref:
                ends.append(idref)

        # Check for ownedEnd with type
        for owned_end in elem.findall('.//{*}ownedEnd'):
            type_id = owned_end.get('type')
            if type_id:
                ends.append(type_id)

        # Need at least 2 ends
        if len(ends) < 2:
            return None

        # Get names from element map
        source_id = ends[0]
        target_id = ends[1]

        source_info = self.element_map.get(source_id)
        target_info = self.element_map.get(target_id)

        if not source_info or not target_info:
            return None

        source_name = source_info[0]
        target_name = target_info[0]

        return UseCaseRelationship(
            source=source_name,
            target=target_name,
            relation_type=RelationType.ASSOCIATION
        )

    def _parse_includes(self, root: ET.Element):
        """Parse Include relationships"""
        for elem in root.iter():
            elem_type = self._get_element_type(elem)
            if elem_type == 'Include':
                relationship = self._create_include(elem)
                if relationship:
                    self.relationships.append(relationship)

    def _create_include(self, elem: ET.Element) -> Optional[UseCaseRelationship]:
        """Create include relationship from Include element"""
        # Get including case (source) and addition (target)
        including_case = elem.get('includingCase')
        addition = elem.get('addition')

        if not including_case or not addition:
            return None

        # Get names from element map
        source_info = self.element_map.get(including_case)
        target_info = self.element_map.get(addition)

        if not source_info or not target_info:
            return None

        source_name = source_info[0]
        target_name = target_info[0]

        return UseCaseRelationship(
            source=source_name,
            target=target_name,
            relation_type=RelationType.INCLUDE,
            label="<<include>>"
        )

    def _parse_extends(self, root: ET.Element):
        """Parse Extend relationships"""
        for elem in root.iter():
            elem_type = self._get_element_type(elem)
            if elem_type == 'Extend':
                relationship = self._create_extend(elem)
                if relationship:
                    self.relationships.append(relationship)

    def _create_extend(self, elem: ET.Element) -> Optional[UseCaseRelationship]:
        """Create extend relationship from Extend element"""
        # Get extended case (target) and extension (source)
        extended_case = elem.get('extendedCase')
        extension = elem.get('extension')

        if not extended_case or not extension:
            return None

        # Get names from element map
        source_info = self.element_map.get(extension)
        target_info = self.element_map.get(extended_case)

        if not source_info or not target_info:
            return None

        source_name = source_info[0]
        target_name = target_info[0]

        # Get condition if present
        condition = elem.get('condition')

        return UseCaseRelationship(
            source=source_name,
            target=target_name,
            relation_type=RelationType.EXTEND,
            label="<<extend>>",
            condition=condition
        )

    def _parse_generalizations(self, root: ET.Element):
        """Parse Generalization relationships (inheritance)"""
        # Track which elements we've already processed to avoid duplicates
        processed = set()

        # Find all elements that have generalization children
        for elem in root.iter():
            elem_id = self._get_element_id(elem)
            elem_type = self._get_element_type(elem)

            # Only process Actor and UseCase elements
            if elem_type not in ['Actor', 'UseCase']:
                continue

            # Find generalization children
            for gen in elem.findall('.//{*}generalization'):
                gen_id = self._get_element_id(gen)

                # Skip if already processed
                if gen_id and gen_id in processed:
                    continue

                if gen_id:
                    processed.add(gen_id)

                relationship = self._create_generalization(elem, gen)
                if relationship:
                    self.relationships.append(relationship)

    def _create_generalization(self, specific_elem: ET.Element,
                               gen_elem: ET.Element) -> Optional[UseCaseRelationship]:
        """Create generalization relationship"""
        # Get specific (child) element
        specific_name = specific_elem.get('name')

        # Get general (parent) element ID
        general_id = gen_elem.get('general')

        if not specific_name or not general_id:
            return None

        # Get general name from element map
        general_info = self.element_map.get(general_id)
        if not general_info:
            return None

        general_name = general_info[0]

        return UseCaseRelationship(
            source=specific_name,  # Child
            target=general_name,   # Parent
            relation_type=RelationType.GENERALIZATION
        )

    def _get_element_id(self, elem: ET.Element) -> Optional[str]:
        """Get element ID from various possible attributes"""
        # Try xmi:id first
        elem_id = elem.get(f'{{{self.NAMESPACES["xmi"]}}}id')
        if elem_id:
            return elem_id

        # Try plain id
        elem_id = elem.get('id')
        if elem_id:
            return elem_id

        # Try xmi:uuid
        elem_id = elem.get(f'{{{self.NAMESPACES["xmi"]}}}uuid')
        if elem_id:
            return elem_id

        return None

    def _extract_diagram_name(self, root: ET.Element) -> str:
        """Extract diagram name from root element"""
        # Try to get name from root
        name = root.get('name')
        if name:
            return name

        # Try to get from first Model element
        for model in root.findall('.//{*}Model'):
            name = model.get('name')
            if name:
                return name

        # Fallback
        return "use_case_diagram"

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        normalized = diagram_type.lower().replace('-', '').replace('_', '')
        return normalized in ['usecase', 'usecasediagram']

    def _preprocess(self, content: str) -> str:
        """Clean up XMI content if needed"""
        return content.strip()
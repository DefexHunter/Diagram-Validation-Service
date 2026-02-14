import networkx as nx
from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram, MessageType
from typing import List, Dict, Set


class SequenceFlowValidator(AbstractValidator):
    """Validates sequence flow and message ordering"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_call_return_balance(diagram)
        self._check_message_cycles(diagram)
        self._check_sequence_number_gaps(diagram)
        self._check_lifecycle_violations(diagram)
        self._analyze_async_patterns(diagram)

        return self.violations

    def _check_call_return_balance(self, diagram: SequenceDiagram):
        """Check that synchronous calls have matching returns"""
        # Track call stack per participant pair with message indices
        call_stacks = {}
        matched_calls = set()  # Track which call indices have been matched

        for i, msg in enumerate(diagram.messages):
            pair = (msg.from_participant, msg.to_participant)
            reverse_pair = (msg.to_participant, msg.from_participant)

            if msg.message_type == MessageType.SYNC:
                # Push call onto stack with index
                if pair not in call_stacks:
                    call_stacks[pair] = []
                call_stacks[pair].append((i, msg))

            elif msg.message_type == MessageType.RETURN:
                # Try to pop matching call from reverse direction
                if reverse_pair in call_stacks and call_stacks[reverse_pair]:
                    # Pop the most recent unmatched call
                    call_idx, call_msg = call_stacks[reverse_pair].pop()
                    matched_calls.add(call_idx)
                else:
                    # Return without matching call - might be valid if it's a response
                    # to a call from earlier in the sequence
                    # Check if there was ANY call from the reverse direction
                    has_any_call = any(
                        m.message_type == MessageType.SYNC and
                        m.from_participant == msg.to_participant and
                        m.to_participant == msg.from_participant
                        for m in diagram.messages[:i]
                    )

                    if not has_any_call:
                        self._add_violation(
                            severity='medium',
                            category='flow',
                            element=f"{msg.from_participant} → {msg.to_participant}",
                            description=f"Return message '{msg.label}' without matching synchronous call",
                            suggestion="Ensure each return message corresponds to a preceding synchronous call"
                        )

        # Check for unmatched calls
        for pair, stack in call_stacks.items():
            for call_idx, unmatched_call in stack:
                if call_idx not in matched_calls:
                    # Check if this is a one-way message (notification pattern)
                    # Look for common notification/display/update patterns
                    is_notification = any(keyword in unmatched_call.label.lower()
                                          for keyword in ['display', 'show', 'notify', 'update', 'send', 'publish'])

                    if not is_notification:
                        self._add_violation(
                            severity='medium',
                            category='flow',
                            element=f"{pair[0]} → {pair[1]}",
                            description=f"Synchronous call '{unmatched_call.label}' without return message",
                            suggestion="Add a return message or use asynchronous message if no response is expected"
                        )

    def _check_message_cycles(self, diagram: SequenceDiagram):
        """Detect circular message flows (potential callback cycles)"""
        # Build directed graph of synchronous message flows
        # Exclude simple request-response pairs
        graph = nx.DiGraph()

        # Track call-return pairs to exclude from cycle detection
        call_return_pairs = set()

        # First pass: identify which message pairs are call-return
        for i, msg in enumerate(diagram.messages):
            if msg.message_type == MessageType.SYNC:
                # Look ahead for matching return
                for j in range(i + 1, len(diagram.messages)):
                    ret_msg = diagram.messages[j]
                    if (ret_msg.message_type == MessageType.RETURN and
                            ret_msg.from_participant == msg.to_participant and
                            ret_msg.to_participant == msg.from_participant):
                        # Mark this as a call-return pair
                        call_return_pairs.add((msg.from_participant, msg.to_participant))
                        break

        # Second pass: build graph excluding edges that are part of simple call-return pairs
        for msg in diagram.messages:
            if msg.message_type == MessageType.SYNC:
                pair = (msg.from_participant, msg.to_participant)
                reverse_pair = (msg.to_participant, msg.from_participant)

                # Only add edge if this doesn't form a simple bidirectional call-return pattern
                # A cycle is problematic if it involves multiple participants OR
                # if there are multiple calls in the same direction
                if reverse_pair in call_return_pairs:
                    # This is part of a request-response pair, skip it for cycle detection
                    continue

                graph.add_edge(msg.from_participant, msg.to_participant, label=msg.label)

        # Find cycles in the filtered graph
        try:
            cycles = list(nx.simple_cycles(graph))

            for cycle in cycles:
                if len(cycle) > 1:  # Ignore self-calls
                    cycle_path = ' → '.join(cycle) + ' → ' + cycle[0]

                    # Get severity based on cycle length
                    if len(cycle) > 3:
                        severity = 'high'
                        description = f"Complex circular message flow detected: {cycle_path}"
                        suggestion = "Consider using asynchronous messages or event-driven architecture to break the cycle"
                    elif len(cycle) == 3:
                        severity = 'medium'
                        description = f"Circular message flow detected: {cycle_path}"
                        suggestion = "Consider if this circular dependency is necessary for your design"
                    else:
                        # Length 2 - only report if it's truly bidirectional (multiple calls each way)
                        forward_count = sum(1 for msg in diagram.messages
                                            if msg.message_type == MessageType.SYNC
                                            and msg.from_participant == cycle[0]
                                            and msg.to_participant == cycle[1])
                        backward_count = sum(1 for msg in diagram.messages
                                             if msg.message_type == MessageType.SYNC
                                             and msg.from_participant == cycle[1]
                                             and msg.to_participant == cycle[0])

                        if forward_count > 1 or backward_count > 1:
                            severity = 'low'
                            description = f"Bidirectional message flow detected: {cycle_path}"
                            suggestion = "Consider if this bidirectional dependency can be simplified"
                        else:
                            continue  # Skip single call-return pairs

                    self._add_violation(
                        severity=severity,
                        category='flow',
                        element=cycle_path,
                        description=description,
                        suggestion=suggestion
                    )
        except:
            pass

    def _check_sequence_number_gaps(self, diagram: SequenceDiagram):
        """Check for large gaps in sequence numbers"""
        numbered_messages = [msg for msg in diagram.messages if msg.sequence_number is not None]

        if len(numbered_messages) < 2:
            return

        # Sort by sequence number
        sorted_messages = sorted(numbered_messages, key=lambda m: m.sequence_number)

        for i in range(len(sorted_messages) - 1):
            current = sorted_messages[i].sequence_number
            next_num = sorted_messages[i + 1].sequence_number
            gap = next_num - current

            # Check for large gaps (might indicate missing messages)
            if gap > 10:
                self._add_violation(
                    severity='low',
                    category='flow',
                    element=f"Messages {current} - {next_num}",
                    description=f"Large gap in sequence numbers: {current} to {next_num} (gap of {gap})",
                    suggestion="Verify if messages are missing or renumber sequences consecutively"
                )

            # Check for duplicate sequence numbers
            elif gap == 0:
                self._add_violation(
                    severity='high',
                    category='flow',
                    element=f"Sequence {current}",
                    description=f"Duplicate sequence number: {current}",
                    suggestion="Ensure each message has a unique sequence number"
                )

    def _check_lifecycle_violations(self, diagram: SequenceDiagram):
        """Check for lifecycle violations (create/destroy ordering)"""
        # Track lifecycle state of each participant
        explicitly_created = set()
        destroyed = set()

        for msg in diagram.messages:
            # Check if participant is destroyed before being explicitly created
            if msg.message_type == MessageType.DESTROY:
                if msg.to_participant not in explicitly_created:
                    self._add_violation(
                        severity='high',
                        category='lifecycle',
                        element=msg.to_participant,
                        description=f"Participant '{msg.to_participant}' destroyed before being created",
                        suggestion="Add a CREATE message before destroying the participant"
                    )

            # Check messages to destroyed participants
            if msg.to_participant in destroyed and msg.message_type != MessageType.DESTROY:
                self._add_violation(
                    severity='high',
                    category='lifecycle',
                    element=msg.to_participant,
                    description=f"Message sent to '{msg.to_participant}' after it was destroyed",
                    suggestion="Remove messages sent after participant destruction"
                )

            # Check messages from destroyed participants
            if msg.from_participant in destroyed:
                self._add_violation(
                    severity='high',
                    category='lifecycle',
                    element=msg.from_participant,
                    description=f"Message sent from '{msg.from_participant}' after it was destroyed",
                    suggestion="Remove messages sent after participant destruction"
                )

            # Process lifecycle messages
            if msg.message_type == MessageType.CREATE:
                if msg.to_participant in explicitly_created:
                    self._add_violation(
                        severity='medium',
                        category='lifecycle',
                        element=msg.to_participant,
                        description=f"Participant '{msg.to_participant}' created multiple times",
                        suggestion="Remove duplicate create messages"
                    )
                explicitly_created.add(msg.to_participant)

            elif msg.message_type == MessageType.DESTROY:
                destroyed.add(msg.to_participant)

    def _analyze_async_patterns(self, diagram: SequenceDiagram):
        """Analyze asynchronous message patterns"""
        total_messages = len(diagram.messages)
        async_messages = len([m for m in diagram.messages if m.message_type == MessageType.ASYNC])

        if total_messages == 0:
            return

        async_ratio = async_messages / total_messages

        # High ratio of async messages might indicate poor design
        if async_ratio > 0.8 and total_messages > 5:
            self._add_violation(
                severity='low',
                category='design',
                element='diagram',
                description=f"High ratio of asynchronous messages ({async_ratio:.0%})",
                suggestion="Consider if some interactions should be synchronous for better clarity"
            )

        # Check for async messages without any follow-up
        for msg in diagram.messages:
            if msg.message_type == MessageType.ASYNC:
                # Check if there's any response (even async)
                has_response = any(
                    m.from_participant == msg.to_participant and
                    m.to_participant == msg.from_participant
                    for m in diagram.messages
                )

                if not has_response and msg.to_participant != msg.from_participant:
                    # This might be intentional (fire-and-forget), so low severity
                    self._add_violation(
                        severity='info',
                        category='design',
                        element=f"{msg.from_participant} → {msg.to_participant}",
                        description=f"Asynchronous message '{msg.label}' has no response",
                        suggestion="Verify if this is intentional (fire-and-forget pattern)"
                    )
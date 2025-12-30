from lark import Lark, Transformer, Token, Tree
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.activity_diagram_schema import *
from typing import List, Dict, Optional
import re

# Fixed grammar with proper whitespace handling
ACTIVITY_GRAMMAR = r"""
    start: statement*

    statement: start_kw          -> start_node
             | stop_kw           -> stop_node  
             | end_kw            -> end_node
             | if_stmt           -> if_statement
             | else_kw branch?    -> else_statement
             | endif_kw          -> endif_statement
             | fork_kw           -> fork_statement
             | fork_again_kw     -> fork_again_statement
             | endfork_kw        -> endfork_statement
             | while_stmt        -> while_statement
             | endwhile_kw       -> endwhile_statement
             | partition_stmt    -> partition_start
             | close_brace       -> partition_end
             | action_stmt       -> action_node


    start_kw: "start"
    stop_kw: "stop"
    end_kw:  "end"

    action_stmt:  COLON action_text SEMICOLON

    action_text: ACTION_TEXT

    if_stmt: IF_KW guard THEN_KW branch    -> if_statement
           | IF_KW guard THEN_KW           -> if_then_only
           | IF_KW guard branch            -> if_statement
           | IF_KW guard                   -> if_guard_only

    guard: LPAREN guard_text RPAREN
    branch: LPAREN branch_text RPAREN

    guard_text:  GUARD_TEXT
    branch_text: BRANCH_TEXT

    else_kw: ELSE_KW
    endif_kw: ENDIF_KW

    fork_kw: FORK_KW
    fork_again_kw: FORK_KW AGAIN_KW
    endfork_kw: END_KW FORK_KW
               | ENDFORK_KW

    while_stmt: WHILE_KW guard
    endwhile_kw: ENDWHILE_KW

    partition_stmt: PARTITION_KW partition_text OPEN_BRACE

    partition_text: PARTITION_TEXT

    close_brace: CLOSE_BRACE

    IF_KW: "if"
    THEN_KW: "then"
    ELSE_KW: "else"
    ENDIF_KW: "endif"
    FORK_KW: "fork" | "split"
    AGAIN_KW: "again"
    ENDFORK_KW: "endfork" | "endsplit"
    WHILE_KW: "while"
    ENDWHILE_KW: "endwhile"
    PARTITION_KW: "partition"
    END_KW: "end"

    COLON: ":"
    SEMICOLON: ";"
    LPAREN: "("
    RPAREN: ")"
    OPEN_BRACE: "{"
    CLOSE_BRACE:  "}"

    ACTION_TEXT: /[^;\n]+/
    GUARD_TEXT: /[^)\n]+/
    BRANCH_TEXT: /[^)\n]+/
    PARTITION_TEXT:  /[^{\n]+/

    COMMENT: "'" /[^\n]*/
           | "//" /[^\n]*/

    DIRECTIVE: "@startuml" | "@enduml" 
             | /title[^\n]*/
             | /skinparam[^\n]*/
             | /note[^\n]*/

    %import common.WS
    %ignore WS
    %ignore COMMENT
    %ignore DIRECTIVE
"""


class ActivityDiagramTransformer(Transformer):
    """Transform parsed tree into ActivityDiagram objects"""

    def __init__(self):
        self.nodes: List[ActivityNode] = []
        self.flows: List[Flow] = []
        self.partitions: List[Partition] = []
        self.node_counter = 0
        self.current_partition = None

        # Track control flow
        self.last_node_id = None
        self.decision_stack = []
        self.fork_stack = []

    def reset(self):
        """Clear accumulated parsed data"""
        self.nodes = []
        self.flows = []
        self.partitions = []
        self.node_counter = 0
        self.current_partition = None
        self.last_node_id = None
        self.decision_stack = []
        self.fork_stack = []

    def _next_node_id(self, prefix: str = "node") -> str:
        """Generate unique node ID"""
        self.node_counter += 1
        return f"{prefix}_{self.node_counter}"

    def _add_flow(self, from_id: str, to_id: str, guard: Optional[str] = None):
        """Add a flow between nodes"""
        if from_id and to_id:
            self.flows.append(Flow(from_node=from_id, to_node=to_id, guard=guard))

    def start(self, items):
        """Create final ActivityDiagram object"""
        return ActivityDiagram(
            name="activity_diagram",
            nodes=self.nodes,
            flows=self.flows,
            partitions=self.partitions
        )

    def action_text(self, items):
        """Extract action text"""
        # items contains the raw Token with the text
        for item in items:
            if isinstance(item, Token):
                text = str(item.value).strip()
                return text if text else "Action"
            elif isinstance(item, str):
                return item.strip() if item.strip() else "Action"
        return "Action"

    def action_stmt(self, items):
        """Process action statement - extract the label text between :  and ;"""
        # items contains:  COLON token, text string, SEMICOLON token
        for item in items:
            if isinstance(item, str) and item.strip():
                # This is the actual action label
                if item not in [':', ';']:
                    return item.strip()
        return "Action"

    def guard_text(self, items):
        """Extract guard text"""
        if items:
            text = str(items[0]).strip()
            return text if text else "condition"
        return "condition"

    def branch_text(self, items):
        """Extract branch text"""
        if items:
            text = str(items[0]).strip()
            return text if text else None
        return None

    def partition_text(self, items):
        """Extract partition text"""
        if items:
            text = str(items[0]).strip()
            return text if text else "Partition"
        return "Partition"

    def start_node(self, items):
        """Parse start node"""
        node_id = self._next_node_id("start")
        node = InitialNode(id=node_id, label="Start", partition=self.current_partition)
        self.nodes.append(node)
        self.last_node_id = node_id
        return node

    def stop_node(self, items):
        """Parse stop node"""
        node_id = self._next_node_id("end")
        node = FinalNode(id=node_id, label="End", partition=self.current_partition, is_flow_final=False)
        self.nodes.append(node)

        if self.last_node_id:
            self._add_flow(self.last_node_id, node_id)

        self.last_node_id = node_id
        return node

    def end_node(self, items):
        """Parse end node (alias for stop)"""
        return self.stop_node(items)

    def action_node(self, items):
        """Parse action node"""
        # items should now contain the processed string from action_stmt
        label = items[0] if items and isinstance(items[0], str) else "Action"

        node_id = self._next_node_id("action")
        node = Action(id=node_id, label=label, partition=self.current_partition)
        self.nodes.append(node)

        if self.last_node_id:
            self._add_flow(self.last_node_id, node_id)

        self.last_node_id = node_id
        return node

    def guard(self, items):
        """Parse guard"""
        for item in items:
            if isinstance(item, str):
                return item
        return "condition"

    def branch(self, items):
        """Parse branch label"""
        for item in items:
            if isinstance(item, str):
                return item
        return None

    def if_statement(self, items):
        """Parse if statement"""
        condition = "condition"
        branch_label = None

        for item in items:
            if isinstance(item, str):
                if not condition or condition == "condition":
                    condition = item
                else:
                    branch_label = item

        # Create decision node
        decision_id = self._next_node_id("decision")
        decision = DecisionNode(id=decision_id, label=f"[{condition}]", partition=self.current_partition)
        self.nodes.append(decision)

        if self.last_node_id:
            self._add_flow(self.last_node_id, decision_id)

        # Create merge node
        merge_id = self._next_node_id("merge")
        merge = MergeNode(id=merge_id, label="Merge", partition=self.current_partition)
        self.nodes.append(merge)

        # Push to stack
        self.decision_stack.append({
            'decision_id': decision_id,
            'merge_id': merge_id,
            'condition': condition,
            'branch_label': branch_label,
            'has_else': False
        })

        self.last_node_id = decision_id
        return decision

    def else_statement(self, items):
        """Parse else statement"""
        if self.decision_stack:
            decision_info = self.decision_stack[-1]
            decision_info['has_else'] = True

            # Connect then branch to merge
            if self.last_node_id and decision_info['merge_id']:
                self._add_flow(self.last_node_id, decision_info['merge_id'])

            # Start else branch from decision
            self.last_node_id = decision_info['decision_id']

        return None

    def if_then_only(self, items):
        """Handle if... then without branch label"""
        return self.if_statement(items)

    def if_guard_only(self, items):
        """Handle if without then keyword"""
        return self.if_statement(items)

    def else_no_branch(self, items):
        """Handle else without branch label"""
        return self.else_statement([])

    def endif_statement(self, items):
        """Parse endif statement"""
        if self.decision_stack:
            decision_info = self.decision_stack.pop()

            # Connect current branch to merge
            if self.last_node_id and decision_info['merge_id']:
                self._add_flow(self.last_node_id, decision_info['merge_id'])

            self.last_node_id = decision_info['merge_id']

        return None

    def fork_statement(self, items):
        """Parse fork statement"""
        fork_id = self._next_node_id("fork")
        fork = ForkNode(id=fork_id, label="Fork", partition=self.current_partition)
        self.nodes.append(fork)

        if self.last_node_id:
            self._add_flow(self.last_node_id, fork_id)

        # Push to stack
        self.fork_stack.append({
            'fork_id': fork_id,
            'branches': []
        })

        self.last_node_id = fork_id
        return fork

    def fork_again_statement(self, items):
        """Parse fork again statement"""
        if self.fork_stack:
            fork_info = self.fork_stack[-1]
            # Save current branch end
            if self.last_node_id != fork_info['fork_id']:
                fork_info['branches'].append(self.last_node_id)
            # Start new branch from fork
            self.last_node_id = fork_info['fork_id']

        return None

    def endfork_statement(self, items):
        """Parse end fork statement"""
        if self.fork_stack:
            fork_info = self.fork_stack.pop()

            # Save last branch
            if self.last_node_id != fork_info['fork_id']:
                fork_info['branches'].append(self.last_node_id)

            # Create join node
            join_id = self._next_node_id("join")
            join = JoinNode(id=join_id, label="Join", partition=self.current_partition)
            self.nodes.append(join)

            # Connect all branches to join
            for branch_end in fork_info['branches']:
                if branch_end and branch_end != fork_info['fork_id']:
                    self._add_flow(branch_end, join_id)

            self.last_node_id = join_id

        return None

    def while_statement(self, items):
        """Parse while statement"""
        condition = "condition"

        for item in items:
            if isinstance(item, str):
                condition = item
                break

        decision_id = self._next_node_id("while_decision")
        decision = DecisionNode(id=decision_id, label=f"[{condition}]", partition=self.current_partition)
        self.nodes.append(decision)

        if self.last_node_id:
            self._add_flow(self.last_node_id, decision_id)

        self.decision_stack.append({
            'decision_id': decision_id,
            'merge_id': None,
            'is_while': True,
            'condition': condition
        })

        self.last_node_id = decision_id
        return decision

    def endwhile_statement(self, items):
        """Parse endwhile statement"""
        if self.decision_stack and self.decision_stack[-1].get('is_while'):
            decision_info = self.decision_stack.pop()

            # Loop back to decision
            if self.last_node_id:
                self._add_flow(self.last_node_id, decision_info['decision_id'])

            self.last_node_id = decision_info['decision_id']

        return None

    def partition_start(self, items):
        """Parse partition start"""
        name = "Partition"

        for item in items:
            if isinstance(item, str):
                name = item
                break

        self.current_partition = name
        partition = Partition(name=name, nodes=[])
        self.partitions.append(partition)

        return partition

    def partition_end(self, items):
        """Parse partition end"""
        self.current_partition = None
        return None


class ActivityDiagramParser(AbstractDiagramParser):
    """Parser for PlantUML activity diagrams"""

    def __init__(self):
        try:
            self.grammar = Lark(ACTIVITY_GRAMMAR, start='start', parser='lalr')
        except Exception as e:
            # Fallback to earley parser if lalr has conflicts
            print(f"Warning: Using Earley parser due to grammar conflicts")
            self.grammar = Lark(ACTIVITY_GRAMMAR, start='start', parser='earley')

        self.transformer = ActivityDiagramTransformer()

    def parse(self, content: str) -> ActivityDiagram:
        """Parse activity diagram content"""
        try:
            # Reset transformer state
            self.transformer.reset()

            # Clean content
            content = self._preprocess_content(content)

            # Parse with Lark
            tree = self.grammar.parse(content)

            # Transform to ActivityDiagram
            diagram = self.transformer.transform(tree)

            return diagram

        except Exception as e:
            raise ValueError(f"Failed to parse activity diagram: {str(e)}")

    def _preprocess_content(self, content: str) -> str:
        """Clean and prepare content for parsing"""
        lines = []
        for line in content.split('\n'):
            line = line.strip()
            # Skip empty lines and certain directives
            if line and not line.startswith(('title', 'skinparam', 'note', "'", '//')):
                # Remove @startuml and @enduml
                if line in ['@startuml', '@enduml']:
                    continue
                if line.startswith(': ') and not line.endswith(';'):
                    line = line + ';'
                lines.append(line)

        result = '\n'.join(lines)
        return result

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        return diagram_type.lower() in ['activity', 'activity_diagram']
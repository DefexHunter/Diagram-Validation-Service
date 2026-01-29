# app/parsers/mermaid/mermaid_activity_diagram_parser.py

from lark import Lark, Transformer, Token, Tree
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.activity_diagram_schema import (
    ActivityDiagram, ActivityNode, InitialNode, FinalNode,
    Action, DecisionNode, MergeNode, ForkNode, JoinNode,
    Flow, Partition, NodeType
)
from typing import List, Dict, Optional
import re

# Mermaid Activity Diagram Grammar (supports flowchart syntax)
MERMAID_ACTIVITY_GRAMMAR = r"""
    start: statement*

    statement: diagram_directive
             | edge_stmt
             | node_stmt
             | subgraph_start
             | subgraph_end

    diagram_directive: "flowchart" direction?
                     | "graph" direction?

    direction: "TD" | "TB" | "BT" | "RL" | "LR"

    // Edge statement must come before node_stmt in priority
    edge_stmt: node_spec arrow edge_label node_spec
             | node_spec arrow node_spec arrow node_spec
             | node_spec arrow node_spec

    // Node statement: just a node definition
    node_stmt: node_spec

    // Node specification: ID with optional shape
    node_spec: node_id node_shape?

    node_shape: "{{" node_text "}}"             -> hexagon_shape
              | "{" node_text "}"               -> rhombus_shape
              | "(((" node_text ")))"           -> double_circle_shape
              | "((" node_text "))"             -> circle_shape
              | "([" node_text "])"             -> stadium_shape
              | "[(" node_text ")]"             -> cylinder_shape
              | "[[" node_text "]]"             -> subroutine_shape
              | "[/" node_text "/]"             -> parallelogram_shape
              | "[\\" node_text "\\]"           -> trapezoid_shape
              | "[" node_text "]"               -> rect_shape
              | "(" node_text ")"               -> round_shape
              | ">" node_text "]"               -> asymmetric_shape

    arrow: ARROW_TOKEN
    ARROW_TOKEN: "--->" | "-->" | "-.->" | "-.->>" | "==>" | "~~~>"
               | "---" | "--" | "-.-" | "===" | "~~~"

    edge_label: EDGE_LABEL

    subgraph_start: "subgraph" subgraph_name

    subgraph_end: "end"

    node_id: NODE_ID
    subgraph_name: SUBGRAPH_NAME

    EDGE_LABEL: /\|[^|]+\|/
    NODE_ID: /[A-Za-z_][A-Za-z0-9_]*/
    SUBGRAPH_NAME: /[^\n]+/

    node_text: NODE_TEXT
    NODE_TEXT: /[^)\]\}|\n]+/

    COMMENT: /%%[^\n]*/

    %import common.WS
    %ignore WS
    %ignore COMMENT
"""


class MermaidActivityTransformer(Transformer):
    """Transform Mermaid flowchart syntax into ActivityDiagram objects"""

    def __init__(self):
        super().__init__()
        self.nodes: Dict[str, ActivityNode] = {}
        self.flows: List[Flow] = []
        self.current_partition: Optional[str] = None
        self.partition_objects: Dict[str, Partition] = {}
        self.node_shape_map: Dict[str, str] = {}  # node_id -> shape
        self.node_text_map: Dict[str, str] = {}  # node_id -> text for analysis

    def reset(self):
        """Clear accumulated parsed data"""
        self.nodes = {}
        self.flows = []
        self.current_partition = None
        self.partition_objects = {}
        self.node_shape_map = {}
        self.node_text_map = {}

    def start(self, items):
        """Return complete ActivityDiagram after post-processing"""
        # First pass: collect all flows and node info
        # Second pass: refine hexagon nodes based on flow patterns
        self._refine_hexagon_nodes()

        return ActivityDiagram(
            name="mermaid_activity_diagram",
            nodes=list(self.nodes.values()),
            flows=self.flows,
            partitions=list(self.partition_objects.values())
        )

    def _refine_hexagon_nodes(self):
        """Analyze flow patterns to correctly classify hexagon nodes as Fork or Join"""
        for node_id, node in list(self.nodes.items()):
            if self.node_shape_map.get(node_id) == 'hexagon':
                # Count incoming and outgoing flows
                incoming = len([f for f in self.flows if f.to_node == node_id])
                outgoing = len([f for f in self.flows if f.from_node == node_id])

                text = self.node_text_map.get(node_id, node_id).lower()

                # Decision logic based on flow patterns and text
                is_fork = False
                is_join = False

                # Check text for explicit keywords
                fork_keywords = ['fork', 'split', 'parallel', 'order', 'send', 'check', 'detection']
                join_keywords = ['join', 'sync', 'merge', 'compile', 'results', 'score', 'sent', 'complete']

                has_fork_keyword = any(kw in text for kw in fork_keywords)
                has_join_keyword = any(kw in text for kw in join_keywords)

                # Flow pattern analysis
                # Fork typically has 1 input, multiple outputs
                # Join typically has multiple inputs, 1 output
                if incoming == 1 and outgoing > 1:
                    is_fork = True
                elif incoming > 1 and outgoing == 1:
                    is_join = True
                elif has_fork_keyword and not has_join_keyword:
                    is_fork = True
                elif has_join_keyword and not has_fork_keyword:
                    is_join = True
                elif incoming > outgoing:
                    is_join = True
                elif outgoing > incoming:
                    is_fork = True
                else:
                    # Default to fork if unclear
                    is_fork = True

                # Create the appropriate node type
                new_node = None
                if is_join:
                    new_node = JoinNode(
                        id=node_id,
                        label=node.label,
                        partition=node.partition
                    )
                else:
                    new_node = ForkNode(
                        id=node_id,
                        label=node.label,
                        partition=node.partition
                    )

                # Replace the node
                self.nodes[node_id] = new_node

    def diagram_directive(self, items):
        """Parse: flowchart TD or graph LR"""
        return None

    def direction(self, items):
        """Parse direction token"""
        return str(items[0]) if items else "TD"

    def node_stmt(self, items):
        """Parse standalone node statement"""
        # Items will contain the node_spec result
        return None

    def edge_stmt(self, items):
        """Parse edge statement: A --> B or A -->|label| B or A --> B --> C"""
        node_specs = []
        edge_label = None

        for item in items:
            if isinstance(item, dict):
                # node_spec returns a dict with id
                node_specs.append(item)
            elif isinstance(item, str):
                # This is the edge label
                edge_label = item
            elif isinstance(item, Token) and item.type == 'EDGE_LABEL':
                # Extract text from |label|
                edge_label = str(item).strip('|').strip()

        # Create flows between consecutive nodes
        for i in range(len(node_specs) - 1):
            source_id = node_specs[i]['id']
            target_id = node_specs[i + 1]['id']

            # Only apply label to the first edge if specified
            guard = edge_label if i == 0 else None

            flow = Flow(
                from_node=source_id,
                to_node=target_id,
                guard=guard,
                label=guard
            )
            self.flows.append(flow)

        return None

    def node_spec(self, items):
        """Parse node specification: NodeID or NodeID[Text]"""
        node_id = None
        node_text = None
        shape_type = None

        for item in items:
            if isinstance(item, Token) and item.type == 'NODE_ID':
                node_id = str(item)
            elif isinstance(item, dict):
                # Shape info from shape rules
                node_text = item.get('text', '')
                shape_type = item.get('shape', 'rectangle')

        if node_id:
            # If we haven't seen this node yet, create it
            if node_id not in self.nodes:
                self.node_shape_map[node_id] = shape_type or 'rectangle'
                self.node_text_map[node_id] = node_text or node_id
                node = self._create_node(node_id, node_text, shape_type)
                self.nodes[node_id] = node

                # Add to current partition if one is active
                if self.current_partition:
                    if self.current_partition not in self.partition_objects:
                        self.partition_objects[self.current_partition] = Partition(
                            name=self.current_partition,
                            nodes=[]
                        )
                    self.partition_objects[self.current_partition].nodes.append(node_id)

        return {'id': node_id, 'text': node_text, 'shape': shape_type}

    def _create_node(self, node_id: str, text: Optional[str], shape: Optional[str]) -> ActivityNode:
        """Create appropriate node type based on shape and content"""
        text = text.strip() if text else node_id

        # Detect node type based on shape and text patterns
        if shape in ['circle', 'double_circle']:
            # Circle nodes are typically start/end nodes
            if re.search(r'(start|begin|initial)', text, re.IGNORECASE):
                return InitialNode(id=node_id, label=text, partition=self.current_partition)
            elif re.search(r'(end|stop|final|terminate|complete)', text, re.IGNORECASE):
                return FinalNode(id=node_id, label=text, partition=self.current_partition, is_flow_final=False)
            else:
                return Action(id=node_id, label=text, partition=self.current_partition, description=text)

        elif shape == 'rhombus':
            # Diamond/rhombus shape indicates decision node
            return DecisionNode(id=node_id, label=text, partition=self.current_partition)

        elif shape == 'hexagon':
            # Hexagon - create temporary fork, will be refined later based on flow analysis
            return ForkNode(id=node_id, label=text, partition=self.current_partition)

        else:
            # Default to Action node for rectangles, rounded, stadium, etc.
            return Action(id=node_id, label=text, partition=self.current_partition, description=text)

    # Shape parsing methods
    def rect_shape(self, items):
        """Rectangle: [text]"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'rectangle'}

    def round_shape(self, items):
        """Round edges: (text)"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'round'}

    def stadium_shape(self, items):
        """Stadium shape: ([text])"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'stadium'}

    def subroutine_shape(self, items):
        """Subroutine: [[text]]"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'subroutine'}

    def cylinder_shape(self, items):
        """Cylinder: [(text)]"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'cylinder'}

    def circle_shape(self, items):
        """Circle: ((text))"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'circle'}

    def double_circle_shape(self, items):
        """Double circle: (((text)))"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'double_circle'}

    def rhombus_shape(self, items):
        """Rhombus/Diamond: {text}"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'rhombus'}

    def hexagon_shape(self, items):
        """Hexagon: {{text}}"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'hexagon'}

    def parallelogram_shape(self, items):
        r"""Parallelogram: [/text/]"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'parallelogram'}

    def trapezoid_shape(self, items):
        r"""Trapezoid: [\text\]"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'trapezoid'}

    def asymmetric_shape(self, items):
        """Asymmetric: >text]"""
        text = str(items[0]) if items else ""
        return {'text': text, 'shape': 'asymmetric'}

    def arrow(self, items):
        """Parse arrow token"""
        return None

    def edge_label(self, items):
        """Parse edge label: |text|"""
        if items and isinstance(items[0], Token):
            # Extract text from |label| format
            label_text = str(items[0]).strip('|').strip()
            return label_text
        return None

    def subgraph_start(self, items):
        """Parse: subgraph Name"""
        if items:
            partition_name = str(items[0]).strip()
            self.current_partition = partition_name
            if partition_name not in self.partition_objects:
                self.partition_objects[partition_name] = Partition(
                    name=partition_name,
                    nodes=[]
                )
        return None

    def subgraph_end(self, items):
        """Parse: end (close subgraph)"""
        self.current_partition = None
        return None

    def node_id(self, items):
        """Parse node ID"""
        return items[0]

    def node_text(self, items):
        """Parse node text"""
        return str(items[0]).strip() if items else ""

    def subgraph_name(self, items):
        """Parse subgraph name"""
        return str(items[0]).strip() if items else ""


class MermaidActivityDiagramParser(AbstractDiagramParser):
    """Parser for Mermaid flowchart/activity diagrams"""

    def __init__(self):
        self.parser = Lark(
            MERMAID_ACTIVITY_GRAMMAR,
            start='start',
            parser='lalr'
        )
        self.transformer = MermaidActivityTransformer()

    def parse(self, content: str) -> ActivityDiagram:
        """Parse Mermaid flowchart content into ActivityDiagram"""
        try:
            # Clean the content
            cleaned = self._preprocess(content)

            # Reset transformer state
            self.transformer.reset()

            # Parse and transform
            tree = self.parser.parse(cleaned)
            diagram = self.transformer.transform(tree)

            return diagram
        except Exception as e:
            raise ValueError(f"Failed to parse Mermaid activity diagram: {str(e)}")

    def _preprocess(self, content: str) -> str:
        """Clean and normalize Mermaid content"""
        # Remove leading/trailing whitespace
        lines = content.strip().split('\n')

        # Remove empty lines and normalize
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('```'):
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if this parser supports the given diagram type"""
        return diagram_type.lower() == 'activity'
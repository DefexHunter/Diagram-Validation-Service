# Example structure based on your existing parsers
import xml.etree.ElementTree as ET
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.activity_diagram_schema import (
    ActivityDiagram, InitialNode, FinalNode, Action,
    DecisionNode, MergeNode, ForkNode, JoinNode, Flow,
    Partition, NodeType
)


class XMIActivityDiagramParser(AbstractDiagramParser):
    """Parser for XMI-formatted UML Activity Diagrams"""

    def __init__(self):
        self.nodes = []
        self.flows = []
        self.partitions = []

    def parse(self, content: str) -> ActivityDiagram:
        """Parse XMI content and return ActivityDiagram object"""
        try:
            root = ET.fromstring(content)

            # Parse different node types
            self._parse_initial_nodes(root)
            self._parse_final_nodes(root)
            self._parse_actions(root)
            self._parse_decision_nodes(root)
            self._parse_merge_nodes(root)
            self._parse_fork_nodes(root)
            self._parse_join_nodes(root)
            self._parse_flows(root)
            self._parse_partitions(root)

            return ActivityDiagram(
                name=self._extract_name(root),
                nodes=self.nodes,
                flows=self.flows,
                partitions=self.partitions
            )
        except Exception as e:
            raise ValueError(f"Failed to parse XMI activity diagram: {str(e)}")

    def _parse_initial_nodes(self, root):
        """Parse InitialNode elements"""
        # XMI: <node xmi:type="uml:InitialNode" xmi:id="..." name="..."/>
        for node in root.findall(".//*[@xmi:type='uml:InitialNode']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            initial = InitialNode(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name')
            )
            self.nodes.append(initial)

    def _parse_final_nodes(self, root):
        """Parse ActivityFinalNode and FlowFinalNode elements"""
        # Activity final nodes
        for node in root.findall(".//*[@xmi:type='uml:ActivityFinalNode']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            final = FinalNode(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name'),
                is_flow_final=False
            )
            self.nodes.append(final)

        # Flow final nodes
        for node in root.findall(".//*[@xmi:type='uml:FlowFinalNode']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            final = FinalNode(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name'),
                is_flow_final=True
            )
            self.nodes.append(final)

    def _parse_actions(self, root):
        """Parse Action/OpaqueAction elements"""
        # XMI: <node xmi:type="uml:OpaqueAction" xmi:id="..." name="..."/>
        for node in root.findall(".//*[@xmi:type='uml:OpaqueAction']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            action = Action(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name'),
                description=node.get('name')
            )
            self.nodes.append(action)

    def _parse_decision_nodes(self, root):
        """Parse DecisionNode elements"""
        for node in root.findall(".//*[@xmi:type='uml:DecisionNode']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            decision = DecisionNode(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name')
            )
            self.nodes.append(decision)

    def _parse_merge_nodes(self, root):
        """Parse MergeNode elements"""
        for node in root.findall(".//*[@xmi:type='uml:MergeNode']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            merge = MergeNode(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name')
            )
            self.nodes.append(merge)

    def _parse_fork_nodes(self, root):
        """Parse ForkNode elements"""
        for node in root.findall(".//*[@xmi:type='uml:ForkNode']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            fork = ForkNode(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name')
            )
            self.nodes.append(fork)

    def _parse_join_nodes(self, root):
        """Parse JoinNode elements"""
        for node in root.findall(".//*[@xmi:type='uml:JoinNode']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            join = JoinNode(
                id=node.get('{http://www.omg.org/XMI}id'),
                label=node.get('name')
            )
            self.nodes.append(join)

    def _parse_flows(self, root):
        """Parse ControlFlow/ActivityEdge elements"""
        # XMI: <edge xmi:type="uml:ControlFlow" xmi:id="..." source="..." target="..." guard="..."/>
        for edge in root.findall(".//*[@xmi:type='uml:ControlFlow']",
                                 namespaces={'xmi': 'http://www.omg.org/XMI'}):
            flow = Flow(
                from_node=edge.get('source'),
                to_node=edge.get('target'),
                guard=edge.get('guard'),
                label=edge.get('name')
            )
            self.flows.append(flow)

    def _parse_partitions(self, root):
        """Parse ActivityPartition elements (swimlanes)"""
        for partition in root.findall(".//*[@xmi:type='uml:ActivityPartition']",
                                      namespaces={'xmi': 'http://www.omg.org/XMI'}):
            part = Partition(
                name=partition.get('name'),
                nodes=[node.get('idref') for node in partition.findall('.//node')]
            )
            self.partitions.append(part)

    def _extract_name(self, root):
        """Extract diagram name from root element"""
        return root.get('name', 'activity_diagram')

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        return diagram_type.lower() == "activity"

    def _preprocess(self, content: str) -> str:
        """Clean up XMI content if needed"""
        return content.strip()
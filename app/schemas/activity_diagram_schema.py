from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
from app.schemas.base_schema import BaseDiagram, DiagramType


class NodeType(Enum):
    INITIAL = "initial"
    FINAL = "final"
    ACTION = "action"
    DECISION = "decision"
    MERGE = "merge"
    FORK = "fork"
    JOIN = "join"
    ACTIVITY_FINAL = "activity_final"


class GuardCondition(Enum):
    """Common guard conditions for decision nodes"""
    TRUE = "true"
    FALSE = "false"
    ELSE = "else"
    CUSTOM = "custom"


@dataclass
class ActivityNode:
    """Base class for all activity nodes"""
    id: str
    node_type: NodeType
    label: Optional[str] = None
    partition: Optional[str] = None  # Swimlane/partition


@dataclass
class InitialNode(ActivityNode):
    """Start point of activity diagram"""

    def __init__(self, id: str, label: Optional[str] = None, partition: Optional[str] = None, **kwargs):
        super().__init__(id=id, node_type=NodeType.INITIAL, label=label, partition=partition)


@dataclass
class FinalNode(ActivityNode):
    """End point of activity diagram"""
    is_flow_final: bool = False  # True if flow final, False if activity final

    def __init__(self, id: str, label: Optional[str] = None, partition: Optional[str] = None,
                 is_flow_final: bool = False, **kwargs):
        node_type = NodeType.FINAL if is_flow_final else NodeType.ACTIVITY_FINAL
        super().__init__(id=id, node_type=node_type, label=label, partition=partition)
        self.is_flow_final = is_flow_final


@dataclass
class Action(ActivityNode):
    """Action/Activity node"""
    description: Optional[str] = None

    def __init__(self, id: str, label: Optional[str] = None, partition: Optional[str] = None,
                 description: Optional[str] = None, **kwargs):
        super().__init__(id=id, node_type=NodeType.ACTION, label=label, partition=partition)
        self.description = description


@dataclass
class DecisionNode(ActivityNode):
    """Decision/branch point"""

    def __init__(self, id: str, label: Optional[str] = None, partition: Optional[str] = None, **kwargs):
        super().__init__(id=id, node_type=NodeType.DECISION, label=label, partition=partition)


@dataclass
class MergeNode(ActivityNode):
    """Merge point for decision branches"""

    def __init__(self, id: str, label: Optional[str] = None, partition: Optional[str] = None, **kwargs):
        super().__init__(id=id, node_type=NodeType.MERGE, label=label, partition=partition)


@dataclass
class ForkNode(ActivityNode):
    """Fork node for parallel execution"""

    def __init__(self, id: str, label: Optional[str] = None, partition: Optional[str] = None, **kwargs):
        super().__init__(id=id, node_type=NodeType.FORK, label=label, partition=partition)


@dataclass
class JoinNode(ActivityNode):
    """Join node to synchronize parallel flows"""

    def __init__(self, id: str, label: Optional[str] = None, partition: Optional[str] = None, **kwargs):
        super().__init__(id=id, node_type=NodeType.JOIN, label=label, partition=partition)


@dataclass
class Flow:
    """Transition/edge between nodes"""
    from_node: str
    to_node: str
    guard: Optional[str] = None  # Condition for the flow
    label: Optional[str] = None


@dataclass
class Partition:
    """Swimlane/partition for grouping activities"""
    name: str
    nodes: List[str] = field(default_factory=list)


@dataclass
class ActivityDiagram(BaseDiagram):
    """Complete activity diagram structure"""
    nodes: List[ActivityNode] = field(default_factory=list)
    flows: List[Flow] = field(default_factory=list)
    partitions: List[Partition] = field(default_factory=list)
    diagram_type: DiagramType = field(default=DiagramType.ACTIVITY, init=False)

    def get_elements(self) -> List[Any]:
        """Return all diagram elements for validation"""
        return self.nodes + self.flows

    def to_dict(self) -> Dict[str, Any]:
        """Serialize diagram to dictionary"""
        return {
            'name': self.name,
            'diagram_type': self.diagram_type.value,
            'nodes': [
                {
                    'id': n.id,
                    'type': n.node_type.value,
                    'label': n.label,
                    'partition': n.partition
                } for n in self.nodes
            ],
            'flows': [
                {
                    'from': f.from_node,
                    'to': f.to_node,
                    'guard': f.guard,
                    'label': f.label
                } for f in self.flows
            ],
            'partitions': [
                {
                    'name': p.name,
                    'nodes': p.nodes
                } for p in self.partitions
            ]
        }

    def get_node_by_id(self, node_id: str) -> Optional[ActivityNode]:
        """Helper to find node by ID"""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def get_incoming_flows(self, node_id: str) -> List[Flow]:
        """Get all flows coming into a node"""
        return [f for f in self.flows if f.to_node == node_id]

    def get_outgoing_flows(self, node_id: str) -> List[Flow]:
        """Get all flows going out from a node"""
        return [f for f in self.flows if f.from_node == node_id]
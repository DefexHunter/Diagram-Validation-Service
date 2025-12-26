from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum


class Visibility(Enum):
    PUBLIC = "public"
    PRIVATE = "private"
    PROTECTED = "protected"
    PACKAGE = "package"


class RelationshipType(Enum):
    ASSOCIATION = "association"
    INHERITANCE = "inheritance"
    DEPENDENCY = "dependency"
    COMPOSITION = "composition"
    AGGREGATION = "aggregation"
    REALIZATION = "realization"


@dataclass
class Attribute:
    name: str
    type: Optional[str] = None
    visibility: Visibility = Visibility. PRIVATE
    is_static: bool = False
    default_value: Optional[str] = None


@dataclass
class Method:
    name: str
    return_type: Optional[str] = None
    visibility: Visibility = Visibility.PUBLIC
    parameters: List[str] = field(default_factory=list)
    is_abstract: bool = False
    is_static: bool = False


@dataclass
class Class:
    name: str
    attributes:  List[Attribute] = field(default_factory=list)
    methods: List[Method] = field(default_factory=list)
    is_abstract: bool = False
    is_interface: bool = False
    stereotypes: List[str] = field(default_factory=list)
    package: Optional[str] = None


@dataclass
class Relationship:
    source: str
    target: str
    type: RelationshipType
    source_multiplicity: Optional[str] = None
    target_multiplicity: Optional[str] = None
    label: Optional[str] = None


@dataclass
class Diagram:
    name: str
    classes: List[Class] = field(default_factory=list)
    relationships: List[Relationship] = field(default_factory=list)
    packages: List[str] = field(default_factory=list)
# app/parsers/xmi/class_diagram_parser.py

import xml.etree.ElementTree as ET
from typing import List, Dict, Optional, Set
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.class_diagram_schema import (
    Diagram, Class, Attribute, Method, Relationship,
    Visibility, RelationshipType
)


class XMIClassDiagramParser(AbstractDiagramParser):
    """
    Parser for XMI 2.x class diagrams (UML 2.x)

    Supports XMI exports from:
    - ArgoUML
    - Enterprise Architect
    - StarUML
    - Visual Paradigm
    - Other UML tools following OMG XMI standard
    """

    def __init__(self):
        """Initialize XMI parser"""
        self.id_to_element = {}  # Cache for resolving references
        self.parent_map = {}  # Maps element to its parent

    def parse(self, content: str) -> Diagram:
        """
        Parse XMI content and return Diagram object

        Args:
            content: XMI file content as string

        Returns:
            Diagram object with parsed classes and relationships

        Raises:
            ValueError: If XMI parsing fails
        """
        try:
            # Parse XML
            root = ET.fromstring(content)

            # Build parent map for tree navigation
            self.parent_map = {c: p for p in root.iter() for c in p}

            # Build ID cache for reference resolution
            self._build_id_cache(root)

            # Extract classes
            classes = self._parse_classes(root)

            # Extract relationships
            relationships = self._parse_relationships(root)

            return Diagram(
                name=self._extract_diagram_name(root),
                classes=classes,
                relationships=relationships
            )

        except ET.ParseError as e:
            raise ValueError(f"Failed to parse XMI: Invalid XML format - {str(e)}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse XMI: {str(e)}")

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        return diagram_type.lower() == "class"

    def _build_id_cache(self, root: ET.Element):
        """Build cache of all elements with xmi:id or id for reference resolution"""
        for elem in root.iter():
            # Try different id attribute formats
            elem_id = None
            for attr in elem.attrib:
                if 'id' in attr.lower():
                    elem_id = elem.get(attr)
                    break

            if elem_id:
                self.id_to_element[elem_id] = elem

    def _extract_diagram_name(self, root: ET.Element) -> str:
        """Extract diagram/model name from XMI"""
        # Try common name attributes
        name = root.get('name', 'xmi_class_diagram')

        # Try to find Model element
        for elem in root.iter():
            if 'Model' in elem.tag and elem.get('name'):
                return elem.get('name')

        return name

    def _parse_classes(self, root: ET.Element) -> List[Class]:
        """Parse all classes from XMI"""
        classes = []
        seen_names: Set[str] = set()

        # Iterate through all elements and find Class/Interface elements
        for elem in root.iter():
            # Check if this is a class or interface element
            is_class = False
            is_interface = False

            # Check tag name
            tag_lower = elem.tag.lower()
            if 'class' in tag_lower and 'packagedelement' not in tag_lower:
                is_class = True
            if 'interface' in tag_lower:
                is_interface = True

            # Check xmi:type attribute
            for attr_name, attr_value in elem.attrib.items():
                if 'type' in attr_name.lower():
                    if 'Class' in attr_value:
                        is_class = True
                    if 'Interface' in attr_value:
                        is_interface = True

            if is_class or is_interface:
                cls = self._parse_class(elem, is_interface)
                if cls and cls.name not in seen_names:
                    classes.append(cls)
                    seen_names.add(cls.name)

        return classes

    def _parse_class(self, class_elem: ET.Element, force_interface: bool = False) -> Optional[Class]:
        """Parse a single class element"""
        name = class_elem.get('name')
        if not name:
            return None

        # Check if abstract or interface
        is_abstract = class_elem.get('isAbstract') == 'true'

        # Determine if interface
        is_interface = force_interface
        for attr_name, attr_value in class_elem.attrib.items():
            if 'type' in attr_name.lower() and 'Interface' in attr_value:
                is_interface = True

        # Parse attributes
        attributes = self._parse_attributes(class_elem)

        # Parse methods (operations)
        methods = self._parse_methods(class_elem)

        return Class(
            name=name,
            attributes=attributes,
            methods=methods,
            is_abstract=is_abstract,
            is_interface=is_interface
        )

    def _parse_attributes(self, class_elem: ET.Element) -> List[Attribute]:
        """Parse attributes (properties) from class element"""
        attributes = []

        # Find all child elements that represent attributes
        for child in class_elem:
            # Check if this is an attribute element
            is_attribute = False
            tag_lower = child.tag.lower()

            if 'ownedattribute' in tag_lower or 'attribute' in tag_lower:
                is_attribute = True

            if not is_attribute:
                continue

            name = child.get('name')
            if not name:
                continue

            # Get type
            type_name = self._resolve_type(child)

            # Get visibility
            visibility = self._parse_visibility(child.get('visibility'))

            # Check if static
            is_static = child.get('isStatic') == 'true'

            # Get default value
            default_value = child.get('defaultValue')

            attributes.append(Attribute(
                name=name,
                type=type_name or 'Object',
                visibility=visibility,
                is_static=is_static,
                default_value=default_value
            ))

        return attributes

    def _parse_methods(self, class_elem: ET.Element) -> List[Method]:
        """Parse methods (operations) from class element"""
        methods = []

        # Find all child elements that represent operations
        for child in class_elem:
            # Check if this is an operation element
            is_operation = False
            tag_lower = child.tag.lower()

            if 'ownedoperation' in tag_lower or 'operation' in tag_lower:
                is_operation = True

            if not is_operation:
                continue

            name = child.get('name')
            if not name:
                continue

            # Get return type
            return_type = self._resolve_return_type(child)

            # Get visibility
            visibility = self._parse_visibility(child.get('visibility'))

            # Parse parameters
            parameters = self._parse_parameters(child)

            # Check if abstract
            is_abstract = child.get('isAbstract') == 'true'

            # Check if static
            is_static = child.get('isStatic') == 'true'

            methods.append(Method(
                name=name,
                return_type=return_type,
                visibility=visibility,
                parameters=parameters,
                is_abstract=is_abstract,
                is_static=is_static
            ))

        return methods

    def _parse_parameters(self, method_elem: ET.Element) -> List[str]:
        """Parse method parameters"""
        parameters = []

        for child in method_elem:
            tag_lower = child.tag.lower()

            if 'ownedparameter' in tag_lower or 'parameter' in tag_lower:
                # Skip return parameters
                direction = child.get('direction', 'in')
                if direction == 'return':
                    continue

                name = child.get('name', 'param')
                type_name = self._resolve_type(child)

                if type_name:
                    parameters.append(f"{name}: {type_name}")
                else:
                    parameters.append(name)

        return parameters

    def _parse_relationships(self, root: ET.Element) -> List[Relationship]:
        """Parse all relationships from XMI"""
        relationships = []

        # Parse generalizations (inheritance)
        relationships.extend(self._parse_generalizations(root))

        # Parse associations
        relationships.extend(self._parse_associations(root))

        # Parse dependencies
        relationships.extend(self._parse_dependencies(root))

        # Parse realizations
        relationships.extend(self._parse_realizations(root))

        return relationships

    def _parse_generalizations(self, root: ET.Element) -> List[Relationship]:
        """Parse inheritance relationships"""
        relationships = []

        for elem in root.iter():
            tag_lower = elem.tag.lower()

            if 'generalization' in tag_lower:
                # Get source (child class) - find parent class element
                source_elem = self._find_parent_class_element(elem)
                source = source_elem.get('name') if source_elem is not None else None

                # Get target (parent class)
                general_ref = elem.get('general')
                target = self._resolve_reference_to_name(general_ref) if general_ref else None

                if source and target:
                    relationships.append(Relationship(
                        source=source,
                        target=target,
                        type=RelationshipType.INHERITANCE
                    ))

        return relationships

    def _parse_associations(self, root: ET.Element) -> List[Relationship]:
        """Parse association relationships"""
        relationships = []

        for elem in root.iter():
            # Check if this is an association
            is_association = False
            tag_lower = elem.tag.lower()

            if 'association' in tag_lower and 'packagedelement' not in tag_lower:
                is_association = True

            # Check xmi:type
            for attr_name, attr_value in elem.attrib.items():
                if 'type' in attr_name.lower() and 'Association' in attr_value:
                    is_association = True

            if not is_association:
                continue

            # Get member ends
            member_ends = []
            for child in elem:
                tag_lower = child.tag.lower()
                if 'memberend' in tag_lower or 'ownedend' in tag_lower:
                    member_ends.append(child)

            if len(member_ends) >= 2:
                source = self._resolve_class_from_property(member_ends[0])
                target = self._resolve_class_from_property(member_ends[1])

                if source and target:
                    # Determine relationship type
                    rel_type = self._determine_association_type(member_ends)

                    # Get multiplicities
                    source_mult = self._get_multiplicity(member_ends[0])
                    target_mult = self._get_multiplicity(member_ends[1])

                    relationships.append(Relationship(
                        source=source,
                        target=target,
                        type=rel_type,
                        source_multiplicity=source_mult,
                        target_multiplicity=target_mult
                    ))

        return relationships

    def _parse_dependencies(self, root: ET.Element) -> List[Relationship]:
        """Parse dependency relationships"""
        relationships = []

        for elem in root.iter():
            tag_lower = elem.tag.lower()

            if 'dependency' in tag_lower and 'packagedelement' not in tag_lower:
                client = elem.get('client')
                supplier = elem.get('supplier')

                source = self._resolve_reference_to_name(client) if client else None
                target = self._resolve_reference_to_name(supplier) if supplier else None

                if source and target:
                    relationships.append(Relationship(
                        source=source,
                        target=target,
                        type=RelationshipType.DEPENDENCY
                    ))

        return relationships

    def _parse_realizations(self, root: ET.Element) -> List[Relationship]:
        """Parse realization relationships (interface implementation)"""
        relationships = []

        for elem in root.iter():
            tag_lower = elem.tag.lower()

            if 'realization' in tag_lower or 'interfacerealization' in tag_lower:
                client = elem.get('client') or elem.get('implementingClassifier')
                supplier = elem.get('supplier') or elem.get('contract')

                source = self._resolve_reference_to_name(client) if client else None
                target = self._resolve_reference_to_name(supplier) if supplier else None

                if source and target:
                    relationships.append(Relationship(
                        source=source,
                        target=target,
                        type=RelationshipType.REALIZATION
                    ))

        return relationships

    # Helper methods

    def _parse_visibility(self, vis_str: Optional[str]) -> Visibility:
        """Convert XMI visibility to Visibility enum"""
        if not vis_str:
            return Visibility.PUBLIC

        mapping = {
            'public': Visibility.PUBLIC,
            'private': Visibility.PRIVATE,
            'protected': Visibility.PROTECTED,
            'package': Visibility.PACKAGE,
        }
        return mapping.get(vis_str.lower(), Visibility.PUBLIC)

    def _resolve_type(self, elem: ET.Element) -> Optional[str]:
        """Resolve type reference to type name"""
        # Try direct type attribute
        type_attr = elem.get('type')
        if type_attr:
            resolved = self._resolve_reference_to_name(type_attr)
            if resolved:
                return resolved

        # Try nested type element
        for child in elem:
            tag_lower = child.tag.lower()
            if 'type' in tag_lower:
                href = child.get('href')
                if href:
                    return self._extract_type_from_href(href)

                # Try idref
                for attr_name in child.attrib:
                    if 'idref' in attr_name.lower():
                        ref = child.get(attr_name)
                        if ref:
                            resolved = self._resolve_reference_to_name(ref)
                            if resolved:
                                return resolved

        return None

    def _resolve_return_type(self, method_elem: ET.Element) -> Optional[str]:
        """Resolve method return type"""
        # Find return parameter
        for child in method_elem:
            tag_lower = child.tag.lower()

            if 'ownedparameter' in tag_lower or 'parameter' in tag_lower:
                if child.get('direction') == 'return':
                    return self._resolve_type(child)

        return None

    def _resolve_reference_to_name(self, ref: str) -> Optional[str]:
        """Resolve XMI reference to element name"""
        if ref in self.id_to_element:
            return self.id_to_element[ref].get('name')
        return None

    def _resolve_class_from_property(self, prop_elem: ET.Element) -> Optional[str]:
        """Resolve class name from association property/member end"""
        type_ref = prop_elem.get('type')
        if type_ref:
            return self._resolve_reference_to_name(type_ref)
        return None

    def _extract_type_from_href(self, href: str) -> str:
        """Extract type name from href"""
        if '#' in href:
            return href.split('#')[-1]
        return href.split('/')[-1].split('.')[0]

    def _get_multiplicity(self, elem: ET.Element) -> Optional[str]:
        """Extract multiplicity from element"""
        # Look for lowerValue and upperValue
        lower = '1'
        upper = '1'

        for child in elem:
            tag_lower = child.tag.lower()
            if 'lowervalue' in tag_lower:
                lower = child.get('value', '1')
            elif 'uppervalue' in tag_lower:
                upper = child.get('value', '1')

        if lower == upper:
            return lower if lower != '1' else None
        elif upper == '*' or upper == '-1':
            return f"{lower}..*"
        else:
            return f"{lower}..{upper}"

    def _determine_association_type(self, member_ends: List[ET.Element]) -> RelationshipType:
        """Determine if association is composition, aggregation, or plain association"""
        for end in member_ends:
            aggregation = end.get('aggregation', 'none')
            if aggregation == 'composite':
                return RelationshipType.COMPOSITION
            elif aggregation == 'shared':
                return RelationshipType.AGGREGATION

        return RelationshipType.ASSOCIATION

    def _find_parent_class_element(self, elem: ET.Element) -> Optional[ET.Element]:
        """Find parent class element by traversing up using parent_map"""
        current = elem

        while current in self.parent_map:
            parent = self.parent_map[current]

            # Check if parent is a class
            if parent.get('name'):
                tag_lower = parent.tag.lower()

                # Check tag name
                if 'class' in tag_lower or 'interface' in tag_lower:
                    # Make sure it's not just 'packagedElement'
                    if 'packagedelement' not in tag_lower:
                        return parent

                # Check xmi:type attribute
                for attr_name, attr_value in parent.attrib.items():
                    if 'type' in attr_name.lower():
                        if 'Class' in attr_value or 'Interface' in attr_value:
                            return parent

            current = parent

        return None
"""Evaluate the embedded ISO rules of the pinned TEI All RNG with Saxon HE."""

from lxml import etree as ET
from saxonche import PySaxonProcessor

from freeze_tei_inputs import RNG, sha

SCH = "{http://purl.oclc.org/dsdl/schematron}"
XSL = "{http://www.w3.org/1999/XSL/Transform}"
PIN = "ecc49f00c37f490b5df716b672e3dba635eb1e49ccd88fb969859498df42c084"


def compile_rules(processor):
    if sha(RNG) != PIN:
        raise ValueError("Check embedded patterns before changing the schema version")
    schema = ET.parse(RNG)
    ns = {x.get("prefix"): x.get("uri") for x in schema.iter(SCH + "ns")}
    style = ET.Element(
        XSL + "stylesheet", nsmap={"xsl": XSL[1:-1], **ns}, version="3.0"
    )
    ET.SubElement(style, XSL + "output", method="text")
    ET.SubElement(style, XSL + "mode", **{"on-no-match": "shallow-skip"})
    # The four multi-rule patterns in this pinned schema use disjoint contexts.
    # next-match checks all applicable patterns before descending once.
    rules = list(schema.iter(SCH + "rule"))
    for number, rule in enumerate(rules, 1):
        template = ET.SubElement(
            style, XSL + "template", match=rule.get("context"), priority=str(number)
        )
        for j, test in enumerate(rule, 1):
            if test.tag == SCH + "let":
                ET.SubElement(
                    template,
                    XSL + "variable",
                    name=test.get("name"),
                    select=test.get("value"),
                )
            elif test.tag in (SCH + "assert", SCH + "report"):
                expr = test.get("test")
                condition = expr if test.tag == SCH + "report" else f"not({expr})"
                block = ET.SubElement(template, XSL + "if", test=condition)
                ET.SubElement(
                    block, XSL + "text"
                ).text = f"{number}.{j} {ET.QName(test).localname} "
                ET.SubElement(block, XSL + "value-of", select="path(.)")
                ET.SubElement(block, XSL + "text").text = "\n"
            elif isinstance(test.tag, str):
                raise ValueError(test.tag)
        ET.SubElement(template, XSL + "next-match")
    if len(rules) != 95:
        raise ValueError("unexpected rule coverage")
    return processor.new_xslt30_processor().compile_stylesheet(
        stylesheet_text=ET.tostring(style, encoding="unicode")
    )


def run(processor, transform, root):
    doc = processor.parse_xml(xml_text=ET.tostring(root, encoding="unicode"))
    return transform.transform_to_string(xdm_node=doc).splitlines()


if __name__ == "__main__":
    with PySaxonProcessor(license=False) as proc:
        compiled = compile_rules(proc)
        print(
            proc.version,
            run(
                proc,
                compiled,
                ET.parse(
                    RNG.parent.parent.parent / "data/o_szd.1222.tei.xml"
                ).getroot(),
            ),
        )

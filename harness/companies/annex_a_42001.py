"""The 38 controls of ISO/IEC 42001:2023 Annex A (Table A.1): ID and title, the fixed reference of the 42001 SoA skill.

Sources checked (2026-11-29), by fetching the full control tables:
  1. https://docs.modulos.ai/frameworks/iso-42001/annexes-a-d      (all 38)
  2. https://www.complyjet.com/blog/iso-42001-checklist            (all 38)
  3. https://www.isms.online/iso-42001/annex-a-controls/           (IDs of all 38, titles of 37; A.10.4 title "Customers" confirmed from its page)
The 38 IDs agree across the three sources, in 9 objectives (A.2 to A.10) with 3, 2, 5, 4, 9, 5, 4, 3 and 3 controls. The titles
agree except in capitalisation and four wordings: A.6.1.2, A.6.1.3, A.7.2 and A.9.3 read "AI system" (singular) in source 1 and
"AI systems" or a reordered phrase in sources 2 and 3; source 1's wording is used (it follows the standard's text as far as the
sources allow it to be known). A fourth public list that was fetched (certpro.com) numbers the controls differently and does not
match any of the three, so it was not used. Not checked against the standard text itself (it is paid): the public sources are the check.
"""
_T = """A.2.2|AI policy
A.2.3|Alignment with other organizational policies
A.2.4|Review of the AI policy
A.3.2|AI roles and responsibilities
A.3.3|Reporting of concerns
A.4.2|Resource documentation
A.4.3|Data resources
A.4.4|Tooling resources
A.4.5|System and computing resources
A.4.6|Human resources
A.5.2|AI system impact assessment process
A.5.3|Documentation of AI system impact assessments
A.5.4|Assessing AI system impact on individuals or groups of individuals
A.5.5|Assessing societal impacts of AI systems
A.6.1.2|Objectives for responsible development of AI system
A.6.1.3|Processes for responsible AI system design and development
A.6.2.2|AI system requirements and specification
A.6.2.3|Documentation of AI system design and development
A.6.2.4|AI system verification and validation
A.6.2.5|AI system deployment
A.6.2.6|AI system operation and monitoring
A.6.2.7|AI system technical documentation
A.6.2.8|AI system recording of event logs
A.7.2|Data for development and enhancement of AI system
A.7.3|Acquisition of data
A.7.4|Quality of data for AI systems
A.7.5|Data provenance
A.7.6|Data preparation
A.8.2|System documentation and information for users
A.8.3|External reporting
A.8.4|Communication of incidents
A.8.5|Information for interested parties
A.9.2|Processes for responsible use of AI systems
A.9.3|Objectives for responsible use of AI system
A.9.4|Intended use of the AI system
A.10.2|Allocating responsibilities
A.10.3|Suppliers
A.10.4|Customers"""
ANNEX_A = [tuple(line.split("|", 1)) for line in _T.split("\n")]
IDS = [i for i, _ in ANNEX_A]
TITLE = dict(ANNEX_A)
assert len(ANNEX_A) == 38 and len(set(IDS)) == 38
_PER = {}
for _i in IDS:
    _PER[_i.split(".")[1]] = _PER.get(_i.split(".")[1], 0) + 1
assert [_PER[str(n)] for n in range(2, 11)] == [3, 2, 5, 4, 9, 5, 4, 3, 3]

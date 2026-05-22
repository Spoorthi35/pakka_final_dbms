"""
Curated real exam questions for built-in subjects.
Synced into QuestionBank on paper generation (idempotent — skips duplicates).
Each row: (text, marks, difficulty, co, po, part_group, sub_part)
"""

from utils.db import execute_query, get_db
from utils.question_filters import is_placeholder_question
from utils.paper_layout import DIFFICULTY_TO_RBT

MIN_QUESTIONS_PER_MODULE = 6

# Computer Networks (CS401) — faculty question set + extras for variety
CS401_QUESTIONS = {
    1: [
        (
            'Explain the components of Data communication with a diagram.',
            6, 'Medium', 'CO1', 'PO1,PO2', 1, 'a',
        ),
        (
            'Demonstrate the use of Mesh, Star and Ring topologies along with advantages and disadvantages.',
            8, 'Medium', 'CO1', 'PO1,PO2', 1, 'b',
        ),
        (
            'Compare and contrast connection oriented and connectionless communication.',
            6, 'Medium', 'CO1', 'PO1,PO2', 1, 'c',
        ),
        (
            'Discuss Fiber optic cable along with advantages and disadvantages.',
            6, 'Medium', 'CO1', 'PO1', 2, 'a',
        ),
        (
            'Explain transmission modes: simplex, half-duplex, and full-duplex with examples.',
            6, 'Easy', 'CO1', 'PO1', 2, 'b',
        ),
        (
            'Compare guided and unguided transmission media with suitable examples.',
            6, 'Medium', 'CO1', 'PO1,PO2', 2, 'c',
        ),
    ],
    2: [
        (
            'Demonstrate the use of OSI model in computer networks with respect to physical, '
            'Data link and Network layer services.',
            8, 'Hard', 'CO2', 'PO1,PO2,PO3', 1, 'a',
        ),
        (
            'Analyze Virtual circuit networks with respect to data transfer phase.',
            6, 'Hard', 'CO2', 'PO1,PO2', 1, 'b',
        ),
        (
            'Explain single bit error and burst error in detail along with a diagram.',
            6, 'Medium', 'CO2', 'PO1,PO2', 1, 'c',
        ),
        (
            'Explain the frame format in High-level Data Link Control (HDLC) with a neat diagram.',
            6, 'Medium', 'CO2', 'PO1,PO2', 2, 'a',
        ),
        (
            'Analyze Bit stuffing and Byte stuffing: character oriented and bit-oriented protocol '
            'with a diagram.',
            8, 'Hard', 'CO2', 'PO1,PO2,PO3', 2, 'b',
        ),
        (
            'Examine the different transition phases in Point-to-Point Protocol (PPP) along with diagram.',
            8, 'Medium', 'CO2', 'PO1,PO2', 2, 'c',
        ),
        (
            'Use the given Data Word 1001 and divisor 1011. Show the generation of CRC codeword '
            'at the sender site and at the receiver site.',
            6, 'Hard', 'CO2', 'PO1,PO3', 2, '',
        ),
        (
            'A pure ALOHA network transmits 200-bit frames on a shared channel of 200 kbps. '
            'Find the throughput if the system (all stations together) produces: '
            '(a) 1000 frames per second, (b) 500 frames per second, (c) 250 frames per second.',
            6, 'Hard', 'CO2', 'PO1,PO2,PO3', 2, '',
        ),
        (
            'Describe the sliding window protocol: Go-Back-N and Selective Repeat.',
            10, 'Hard', 'CO2', 'PO1,PO2,PO3', 2, '',
        ),
        (
            'Describe the Stop-and-Wait ARQ protocol with a timing diagram.',
            10, 'Medium', 'CO2', 'PO1,PO2', 2, '',
        ),
        (
            'Explain selective repeat ARQ with a suitable example and diagram.',
            8, 'Hard', 'CO2', 'PO1,PO2,PO3', 1, 'c',
        ),
        (
            'Explain piggybacking and flow control in the data link layer.',
            6, 'Medium', 'CO2', 'PO1', 2, 'c',
        ),
    ],
    3: [
        (
            'Discuss Routing and Forwarding process with a diagram.',
            5, 'Medium', 'CO3', 'PO1,PO2', 1, 'a',
        ),
        (
            'Examine the working of Acknowledgement packet under setup Phase in Virtual-Circuit '
            'Approach (Connection-Oriented Service).',
            5, 'Medium', 'CO3', 'PO1,PO2', 1, 'b',
        ),
        (
            'Explain subnetting. Given IP 192.168.1.0/24, create 4 subnets with host ranges.',
            10, 'Hard', 'CO3', 'PO1,PO3', 1, 'c',
        ),
        (
            'Explain IPv4 Address space with respect to address notation and hierarchy.',
            5, 'Medium', 'CO3', 'PO1,PO2', 2, 'a',
        ),
        (
            'Analyze Network layer service communication between Alice and Bob with a neat diagram.',
            5, 'Hard', 'CO3', 'PO1,PO2,PO3', 2, 'b',
        ),
        (
            'Describe the working of DNS with iterative and recursive queries.',
            5, 'Medium', 'CO3', 'PO1,PO2', 2, 'c',
        ),
        (
            'Explain the TCP three-way handshake mechanism with a diagram.',
            5, 'Medium', 'CO3', 'PO1,PO2', 2, 'a',
        ),
        (
            'Compare distance vector and link state routing algorithms.',
            8, 'Hard', 'CO3', 'PO1,PO2,PO3', 2, 'b',
        ),
        (
            'Explain NAT (Network Address Translation) and its types with examples.',
            5, 'Medium', 'CO3', 'PO1,PO2', 1, 'c',
        ),
        (
            'Explain ICMP message types and their role in network troubleshooting.',
            5, 'Easy', 'CO3', 'PO1', 2, 'c',
        ),
    ],
    4: [
        (
            'Describe the working of IPv6 addressing and compare with IPv4.',
            6, 'Medium', 'CO4', 'PO1,PO2', 1, 'a',
        ),
        (
            'Explain transport layer multiplexing and demultiplexing with a diagram.',
            6, 'Medium', 'CO4', 'PO1,PO2', 1, 'b',
        ),
        (
            'Discuss congestion control in TCP: slow start, congestion avoidance, fast retransmit.',
            8, 'Hard', 'CO4', 'PO1,PO2,PO3', 1, 'c',
        ),
        (
            'Explain UDP header format and when UDP is preferred over TCP.',
            5, 'Easy', 'CO4', 'PO1', 2, 'a',
        ),
        (
            'Analyze socket programming interface for client-server communication.',
            6, 'Medium', 'CO4', 'PO1,PO3', 2, 'b',
        ),
        (
            'Explain email protocols SMTP, POP3, and IMAP with message flow diagram.',
            6, 'Medium', 'CO4', 'PO1,PO2', 2, 'c',
        ),
        (
            'Explain wireless LAN (IEEE 802.11) architecture and components.',
            6, 'Medium', 'CO4', 'PO1,PO2', 2, 'a',
        ),
        (
            'Describe Mobile IP addressing and agent operations.',
            6, 'Medium', 'CO4', 'PO1,PO2', 2, 'b',
        ),
        (
            'Explain Quality of Service (QoS) techniques: scheduling and policing.',
            6, 'Hard', 'CO4', 'PO1,PO2,PO3', 2, 'c',
        ),
    ],
    5: [
        (
            'Explain the HTTP request-response model and common methods (GET, POST, PUT).',
            6, 'Medium', 'CO5', 'PO1,PO2', 1, 'a',
        ),
        (
            'Describe FTP operation and compare active mode vs passive mode.',
            6, 'Medium', 'CO5', 'PO1,PO2', 1, 'b',
        ),
        (
            'Explain SMTP protocol flow for sending email between mail servers.',
            6, 'Medium', 'CO5', 'PO1,PO2', 1, 'c',
        ),
        (
            'Explain HTTPS and the role of SSL/TLS in secure communication.',
            6, 'Medium', 'CO5', 'PO1,PO2', 2, 'a',
        ),
        (
            'Discuss firewall types: packet-filtering, proxy, and stateful inspection.',
            8, 'Hard', 'CO5', 'PO1,PO2,PO3', 2, 'b',
        ),
        (
            'Compare symmetric-key and public-key cryptography with examples.',
            6, 'Hard', 'CO5', 'PO1,PO2,PO3', 2, 'c',
        ),
        (
            'Explain DHCP four-way handshake (DORA) process with a diagram.',
            6, 'Medium', 'CO5', 'PO1,PO2', 2, '',
        ),
        (
            'Describe SNMP architecture: managers, agents, and MIB.',
            6, 'Easy', 'CO5', 'PO1', 2, '',
        ),
    ],
    6: [
        (
            'Explain emerging network technologies: SDN and NFV with architecture diagram.',
            6, 'Hard', 'CO6', 'PO1,PO2,PO3', 1, 'a',
        ),
        (
            'Discuss IoT communication protocols: MQTT and CoAP.',
            6, 'Medium', 'CO6', 'PO1,PO2', 1, 'b',
        ),
        (
            'Explain cloud networking concepts: VPC, subnets, and load balancers.',
            6, 'Medium', 'CO6', 'PO1,PO2', 1, 'c',
        ),
        (
            'Analyze network performance metrics and tools (ping, traceroute, Wireshark).',
            6, 'Medium', 'CO6', 'PO1,PO3', 2, 'a',
        ),
        (
            'Explain VLAN concepts and inter-VLAN routing with a diagram.',
            6, 'Medium', 'CO6', 'PO1,PO2', 2, 'b',
        ),
        (
            'Describe network troubleshooting methodology with a case study.',
            6, 'Medium', 'CO6', 'PO1,PO2', 2, 'c',
        ),
    ],
}

BUILTIN_BY_SUBJECT = {
    'CS401': CS401_QUESTIONS,
}


def _question_bank_columns():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('PRAGMA table_info(QuestionBank)')
    cols = {row[1] for row in cur.fetchall()}
    cur.close()
    conn.close()
    return cols


def ensure_builtin_questions(subject_id, subject_code, faculty_id=1):
    """Insert all catalog questions that are not already in the bank."""
    catalog = BUILTIN_BY_SUBJECT.get(subject_code)
    if not catalog:
        return 0

    existing = execute_query(
        'SELECT question_text FROM QuestionBank WHERE subject_id = %s',
        (subject_id,), fetchall=True,
    )
    existing_texts = {
        r['question_text'].strip().lower()
        for r in existing
        if not is_placeholder_question(r['question_text'])
    }

    qb_cols = _question_bank_columns()
    has_structure = 'part_group' in qb_cols and 'sub_part' in qb_cols
    inserted = 0

    for module, questions in catalog.items():
        for row in questions:
            text, marks, diff, co, po, part_group, sub_part = row
            key = text.strip().lower()
            if key in existing_texts:
                continue
            rbt = DIFFICULTY_TO_RBT.get(diff, 'L2')
            sp = sub_part if sub_part else None
            if has_structure:
                execute_query(
                    """INSERT INTO QuestionBank
                       (subject_id, question_text, module_number, marks, difficulty_level,
                        co_mapping, po_mapping, part_group, sub_part, rbt_level, added_by)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                    (
                        subject_id, text, module, marks, diff, co, po,
                        part_group, sp, rbt, faculty_id,
                    ),
                    commit=True,
                )
            else:
                execute_query(
                    """INSERT INTO QuestionBank
                       (subject_id, question_text, module_number, marks, difficulty_level,
                        co_mapping, po_mapping, added_by)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    (subject_id, text, module, marks, diff, co, po, faculty_id),
                    commit=True,
                )
            existing_texts.add(key)
            inserted += 1

    return inserted


def sync_all_builtin_subjects():
    """Sync every built-in subject catalog into the database."""
    subjects = execute_query(
        'SELECT subject_id, subject_code FROM Subject ORDER BY subject_id',
        fetchall=True,
    )
    total = 0
    for sub in subjects:
        total += ensure_builtin_questions(sub['subject_id'], sub['subject_code'])
    return total

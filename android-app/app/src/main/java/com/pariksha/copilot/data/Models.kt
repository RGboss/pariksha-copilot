package com.pariksha.copilot.data

import kotlinx.serialization.Serializable

@Serializable
data class UserProfile(
    val name: String,
    val email: String,
    val targetExam: String = "SEBI Grade A (IT Stream)",
    val token: String = "",
    val isLoggedIn: Boolean = false,
    val streakDays: Int = 7,
    val dailyTargetHours: Int = 5
)

@Serializable
data class ChatMessage(
    val id: String = java.util.UUID.randomUUID().toString(),
    val role: String, // "user" or "model"
    val content: String,
    val timestamp: Long = System.currentTimeMillis(),
    val isLoading: Boolean = false,
    val isError: Boolean = false
)

@Serializable
data class ModelInfo(
    val id: String,
    val name: String,
    val description: String = ""
)

@Serializable
data class FlashcardItem(
    val id: String,
    val question: String,
    val answer: String,
    val topic: String,
    val box: Int = 1, // Leitner box 1 to 5
    val difficulty: String = "Medium",
    val isFlipped: Boolean = false
)

@Serializable
data class StudyTaskItem(
    val id: String,
    val title: String,
    val subject: String,
    val estimatedMinutes: Int,
    val isCompleted: Boolean = false,
    val priority: String = "High" // High, Medium, Low
)

val AVAILABLE_MODELS = listOf(
    ModelInfo("gemini-2.5-flash", "Gemini 2.5 Flash", "Super fast, high quality exam tutor"),
    ModelInfo("gemini-2.5-pro", "Gemini 2.5 Pro", "Deepest reasoning for complex mains"),
    ModelInfo("gemini-2.0-flash", "Gemini 2.0 Flash", "Latest generation low-latency model"),
    ModelInfo("gemini-1.5-flash", "Gemini 1.5 Flash", "Lightweight, cost-effective"),
    ModelInfo("gemini-1.5-pro", "Gemini 1.5 Pro", "Long context analysis for full papers")
)

val EXAM_OPTIONS = listOf(
    "SEBI Grade A (IT Stream)",
    "SBI SCO (Deputy Manager IT)",
    "IBPS SO (IT Officer Scale-I)",
    "IBPS PO (Probationary Officer)",
    "RBI Grade B (General/DEPR)",
    "UPSC CSE 2027 (IAS/IPS)",
    "SSC CGL (Tier 1 & 2)",
    "Railways RRB NTPC",
    "GATE CSE / IT",
    "NABARD Grade A Officer",
    "Custom / State PSC"
)

val DEFAULT_SELECTED_EXAMS = listOf("SEBI Grade A (IT Stream)")

data class ExamProfile(
    val exam: String,
    val tag: String,
    val subject: String,
    val topic: String,
    val sessionTitle: String,
    val materialTitle: String,
    val materialSummary: String,
    val materialUrl: String,
    val newsTitle: String,
    val newsSummary: String,
    val newsUrl: String,
    val paperTitle: String,
    val paperSummary: String,
    val paperUrl: String
)

val EXAM_PROFILES: Map<String, ExamProfile> = listOf(
    ExamProfile(
        exam = "SEBI Grade A (IT Stream)",
        tag = "SEBI Grade A",
        subject = "Securities Law & IT",
        topic = "SEBI Act, PIT Regulations & DBMS Normalization",
        sessionTitle = "SEBI Grade A: IT Professional Knowledge + Securities Law",
        materialTitle = "SEBI Grade A IT Stream: Securities Law & DBMS Revision Sheet",
        materialSummary = "SEBI Act 1992, PIT Regulations 2015, ICDR norms, DBMS normalization and networking essentials in one sheet.",
        materialUrl = "https://www.sebi.gov.in/careers.html",
        newsTitle = "SEBI Grade A 2026: Phase I & Phase II IT Stream Pattern Out",
        newsSummary = "Objective Phase I plus descriptive Phase II with IT professional knowledge. Focus on securities law, DBMS, networks and financial awareness.",
        newsUrl = "https://www.sebi.gov.in/careers.html",
        paperTitle = "SEBI Grade A IT Stream Previous Year Paper & Answer Key",
        paperSummary = "Memory-based Phase I and Phase II IT questions covering DBMS, networking, security and SEBI regulations.",
        paperUrl = "https://www.sebi.gov.in/careers.html"
    ),
    ExamProfile(
        exam = "SBI SCO (Deputy Manager IT)",
        tag = "SBI SCO",
        subject = "Banking Tech & System Design",
        topic = "Core Banking Systems, DBMS, Networking & Information Security",
        sessionTitle = "SBI SCO: Banking Technology & System Design Sprint",
        materialTitle = "SBI SCO IT: Core Banking, Networking & Security Notes",
        materialSummary = "Core banking architecture, DBMS transactions, network security, SSL/TLS and banking IT regulations.",
        materialUrl = "https://sbi.co.in/web/careers",
        newsTitle = "SBI SCO Deputy Manager IT: Exam Pattern & Syllabus Update",
        newsSummary = "Covers professional knowledge in IT, banking awareness and system design along with interview preparation.",
        newsUrl = "https://sbi.co.in/web/careers",
        paperTitle = "SBI SCO IT Officer Previous Year Paper",
        paperSummary = "Previous year professional knowledge questions on DBMS, OS, networking, software engineering and banking tech.",
        paperUrl = "https://sbi.co.in/web/careers"
    ),
    ExamProfile(
        exam = "IBPS SO (IT Officer Scale-I)",
        tag = "IBPS SO",
        subject = "IT Professional Knowledge",
        topic = "DBMS, Operating Systems, Networks & Web Technologies",
        sessionTitle = "IBPS SO IT Officer: Professional Knowledge Drill",
        materialTitle = "IBPS SO IT Officer Professional Knowledge Capsule",
        materialSummary = "DBMS, OS, computer networks, software engineering, data structures and web technologies quick revision.",
        materialUrl = "https://www.ibps.in/",
        newsTitle = "IBPS SO IT Officer Scale-I: Prelims & Mains Exam Update",
        newsSummary = "Professional knowledge carries high weightage in Mains. Practice IT PYQs and timing under CBT conditions.",
        newsUrl = "https://www.ibps.in/",
        paperTitle = "IBPS SO IT Officer Scale-I Professional Knowledge PYQ",
        paperSummary = "Previous year questions on DBMS, Operating Systems, Networks, Software Engineering and Web Technologies.",
        paperUrl = "https://www.ibps.in/"
    ),
    ExamProfile(
        exam = "IBPS PO (Probationary Officer)",
        tag = "IBPS PO",
        subject = "Quant, Reasoning & Banking Awareness",
        topic = "Data Interpretation, Puzzles, English & Banking Current Affairs",
        sessionTitle = "IBPS PO: Quant, Reasoning & Banking Awareness Practice",
        materialTitle = "IBPS PO Prelims & Mains: Quant, Reasoning Formula Notes",
        materialSummary = "Shortcut formulas for DI, arithmetic, puzzles and banking awareness capsules for Prelims and Mains.",
        materialUrl = "https://www.ibps.in/",
        newsTitle = "IBPS PO 2026: Preliminary Exam Dates & Sectional Strategy",
        newsSummary = "Focus on high-accuracy attempts in Reasoning and Quant while maintaining sectional cutoffs.",
        newsUrl = "https://www.ibps.in/",
        paperTitle = "IBPS PO Previous Year Paper with Solutions",
        paperSummary = "Memory-based Prelims and Mains papers with detailed solutions for Quant, Reasoning, English and GA.",
        paperUrl = "https://www.ibps.in/"
    ),
    ExamProfile(
        exam = "RBI Grade B (General/DEPR)",
        tag = "RBI Grade B",
        subject = "Economics & Finance",
        topic = "Monetary Policy, RBI Instruments & Economic Survey",
        sessionTitle = "RBI Grade B: Economics, Finance & Phase I Practice",
        materialTitle = "Monetary Policy & RBI Instruments Capsule",
        materialSummary = "Repo, reverse repo, CRR, SLR, MSF, OMO and the liquidity adjustment facility corridor in crisp bullet points.",
        materialUrl = "https://www.rbi.org.in/FinancialEducation/Home.aspx",
        newsTitle = "RBI Grade B 2026: Phase I & Phase II Notification and Pattern",
        newsSummary = "General Awareness, English, Quant and Reasoning in Phase I; Economics, Finance and Management in Phase II.",
        newsUrl = "https://www.rbi.org.in/Scripts/BS_Careers.aspx",
        paperTitle = "RBI Grade B Phase I Previous Year Paper + Answer Key",
        paperSummary = "Full-length memory-based paper covering General Awareness, English, Quant and Reasoning with detailed solutions.",
        paperUrl = "https://www.rbi.org.in/Scripts/BS_Careers.aspx"
    ),
    ExamProfile(
        exam = "UPSC CSE 2027 (IAS/IPS)",
        tag = "UPSC CSE",
        subject = "Polity, History & Current Affairs",
        topic = "Polity, Economy, CSAT & Answer Writing Practice",
        sessionTitle = "UPSC CSE: GS Foundation & Prelims-cum-Mains Revision",
        materialTitle = "Polity Quick Notes: Fundamental Rights & DPSP Mapping",
        materialSummary = "Article-wise chart, landmark amendments, writ jurisdiction and directive principles for fast revision.",
        materialUrl = "https://www.upsc.gov.in/",
        newsTitle = "UPSC CSE Prelims 2026: CSAT Qualifying Strategy That Works",
        newsSummary = "Clear CSAT with a 2-minute-per-question cap. Practise comprehension and basic numeracy daily without neglecting GS.",
        newsUrl = "https://www.upsc.gov.in/",
        paperTitle = "UPSC CSE Prelims Previous Year Question Papers (GS + CSAT)",
        paperSummary = "Topic-wise previous year questions with answer keys and elimination techniques for Prelims.",
        paperUrl = "https://www.upsc.gov.in/"
    ),
    ExamProfile(
        exam = "SSC CGL (Tier 1 & 2)",
        tag = "SSC CGL",
        subject = "Quant & Reasoning",
        topic = "Quantitative Aptitude, Reasoning, English & GK",
        sessionTitle = "SSC CGL: Tier I Speed & Accuracy Sectional Sprint",
        materialTitle = "SSC CGL Tier I & II: Quant & Reasoning Shortcut Notes",
        materialSummary = "High-frequency quant formulas, reasoning patterns, English grammar rules and static GK revision.",
        materialUrl = "https://ssc.gov.in/",
        newsTitle = "SSC CGL Tier I Shift-Wise Paper Analysis & Expected Cutoff",
        newsSummary = "Balance speed and accuracy across the four sections. Attempt easy Quant and Reasoning sets first for maximum score.",
        newsUrl = "https://ssc.gov.in/",
        paperTitle = "SSC CGL Tier I Previous Year Papers with Solutions",
        paperSummary = "Shift-wise memory-based papers with detailed solutions and difficulty analysis.",
        paperUrl = "https://ssc.gov.in/"
    ),
    ExamProfile(
        exam = "Railways RRB NTPC",
        tag = "RRB NTPC",
        subject = "General Awareness & Reasoning",
        topic = "Mathematics, General Intelligence, General Awareness & Science",
        sessionTitle = "RRB NTPC: CBT 1 & CBT 2 Mixed Practice Sprint",
        materialTitle = "RRB NTPC: Maths, Reasoning & General Awareness Capsule",
        materialSummary = "CBT 1 and CBT 2 high-yield notes covering arithmetic, reasoning, current affairs and general science.",
        materialUrl = "https://indianrailways.gov.in/railwayboard/view_section.jsp?lang=0&id=0,1,304,366,554",
        newsTitle = "RRB NTPC 2026: CBT Exam Dates & Sectional Weightage",
        newsSummary = "Plan daily sectional tests for Maths and Reasoning while revising current affairs and static GK.",
        newsUrl = "https://indianrailways.gov.in/railwayboard/view_section.jsp?lang=0&id=0,1,304,366,554",
        paperTitle = "RRB NTPC Previous Year Papers (CBT 1 & CBT 2)",
        paperSummary = "Memory-based CBT questions with solutions for Maths, Reasoning and General Awareness.",
        paperUrl = "https://indianrailways.gov.in/railwayboard/view_section.jsp?lang=0&id=0,1,304,366,554"
    ),
    ExamProfile(
        exam = "GATE CSE / IT",
        tag = "GATE CS",
        subject = "Core Computer Science",
        topic = "Data Structures, Algorithms, DBMS, OS & Networks",
        sessionTitle = "GATE CS: Core CS Problem Solving & PYQ Drill",
        materialTitle = "GATE CSE/IT: DBMS, OS, Networks & Algorithms Revision Notes",
        materialSummary = "Formula sheet and concept capsules for Algorithms, DBMS, Operating Systems, Networks and Digital Logic.",
        materialUrl = "https://gate2026.iitb.ac.in/",
        newsTitle = "GATE CSE 2026: Exam Pattern, Syllabus & Important Dates",
        newsSummary = "Computer Science paper covers core theory with numerical answer type questions. Practice previous year sets weekly.",
        newsUrl = "https://gate2026.iitb.ac.in/",
        paperTitle = "GATE CSE Previous Year Questions Topic-Wise PDF",
        paperSummary = "Topic-wise GATE CSE PYQs with solutions and difficulty tags for focused revision.",
        paperUrl = "https://gate2026.iitb.ac.in/"
    ),
    ExamProfile(
        exam = "NABARD Grade A Officer",
        tag = "NABARD Grade A",
        subject = "Agriculture & Rural Development",
        topic = "Rural Economy, Agriculture Schemes & Banking Awareness",
        sessionTitle = "NABARD Grade A: Agri Economy & Rural Development Sprint",
        materialTitle = "NABARD Grade A: Agriculture & Rural Development Capsule",
        materialSummary = "Key government schemes, agri-economics, rural banking and current affairs summaries.",
        materialUrl = "https://www.nabard.org/careers.aspx",
        newsTitle = "NABARD Grade A 2026: Notification, Pattern & Syllabus",
        newsSummary = "Phase I covers General Awareness, English, Quant and Reasoning with a focus on rural development.",
        newsUrl = "https://www.nabard.org/careers.aspx",
        paperTitle = "NABARD Grade A Previous Year Paper & Cutoff Analysis",
        paperSummary = "Previous year Phase I and Phase II papers with solutions for ESI, ARD and general sections.",
        paperUrl = "https://www.nabard.org/careers.aspx"
    ),
    ExamProfile(
        exam = "Custom / State PSC",
        tag = "State PSC",
        subject = "State GK & General Studies",
        topic = "State-specific GK, Polity, History & Current Affairs",
        sessionTitle = "State PSC: Strong Foundation & Daily Revision Plan",
        materialTitle = "State PSC: General Studies & State GK Revision Planner",
        materialSummary = "State-specific polity, geography, history, economy and current affairs revision checklists.",
        materialUrl = "https://www.upsc.gov.in/",
        newsTitle = "State PSC 2026: Notification Updates & Prelims Strategy",
        newsSummary = "Track state commission notifications, prelims patterns and syllabus updates in one place.",
        newsUrl = "https://www.upsc.gov.in/",
        paperTitle = "State PSC Prelims Previous Year Paper Archive",
        paperSummary = "Previous year prelims papers with answer keys and topic-wise analysis.",
        paperUrl = "https://www.upsc.gov.in/"
    )
).associateBy { it.exam }

fun examProfileFor(exam: String): ExamProfile = EXAM_PROFILES[exam] ?: EXAM_PROFILES.values.first()

fun sanitizeExamSelection(exams: Collection<String>): List<String> {
    val cleaned = exams.map { it.trim() }.filter { it.isNotBlank() }.distinct()
    if (cleaned.isEmpty()) return DEFAULT_SELECTED_EXAMS
    val ordered = EXAM_OPTIONS.filter { it in cleaned }
    val extras = cleaned.filter { it !in EXAM_OPTIONS }
    return (ordered + extras).ifEmpty { DEFAULT_SELECTED_EXAMS }
}

fun examSelectionLabel(exams: Collection<String>): String =
    sanitizeExamSelection(exams).joinToString(", ")

private fun examSlug(exam: String): String =
    exam.lowercase().replace(Regex("[^a-z0-9]+"), "-").trim('-')

fun buildDailyPlanForExams(exams: Collection<String>): List<DailyPlanSession> {
    val selected = sanitizeExamSelection(exams)
    val slots = listOf("07:00", "09:00", "11:00", "13:00", "15:00", "17:00", "19:00", "21:00")
    return selected.mapIndexed { index, exam ->
        val profile = examProfileFor(exam)
        DailyPlanSession(
            id = "plan-${examSlug(exam)}",
            timeSlot = slots.getOrElse(index) { "%02d:00".format(7 + (index % 14)) },
            title = profile.sessionTitle,
            subject = profile.subject,
            topic = "${profile.tag}: ${profile.topic}",
            durationMinutes = 45 + (index % 3) * 10,
            sessionType = if (index % 3 == 2) "practice" else "concept",
            isCompleted = false
        )
    }
}

fun buildExamNewsFeedForExams(exams: Collection<String>): List<ExamNewsItem> {
    val selected = sanitizeExamSelection(exams)
    return selected.flatMapIndexed { index, exam ->
        val profile = examProfileFor(exam)
        val slug = examSlug(exam)
        listOf(
            ExamNewsItem(
                id = "news-$slug",
                title = profile.newsTitle,
                summary = profile.newsSummary,
                source = "Exam Update • ${profile.tag}",
                category = "Gov Exam News",
                badge = if (index == 0) "🔥 HOT" else "⚡ UPDATE",
                timeAgo = "${1 + index}h ago",
                url = profile.newsUrl,
                itemType = "news",
                examTag = profile.tag
            ),
            ExamNewsItem(
                id = "material-$slug",
                title = profile.materialTitle,
                summary = profile.materialSummary,
                source = "Pariksha Study Desk",
                category = "Study Material",
                badge = "📘 MATERIAL",
                timeAgo = "Today",
                url = profile.materialUrl,
                itemType = "material",
                examTag = profile.tag
            ),
            ExamNewsItem(
                id = "paper-$slug",
                title = profile.paperTitle,
                summary = profile.paperSummary,
                source = "${profile.tag} PYQ Archive",
                category = "Previous Papers",
                badge = "📝 PYQ",
                timeAgo = "${1 + index}d ago",
                url = profile.paperUrl,
                itemType = "paper",
                examTag = profile.tag
            )
        )
    }
}

val DEFAULT_FLASHCARDS = listOf(
    FlashcardItem(
        id = "fc-1",
        question = "What is the primary role and statutory objective of SEBI under the SEBI Act, 1992?",
        answer = "To protect the interests of investors in securities, promote the development of, and regulate the securities market in India through registration, insider trading prevention, and market surveillance.",
        topic = "Securities Market Regulations",
        box = 1,
        difficulty = "High Yield"
    ),
    FlashcardItem(
        id = "fc-2",
        question = "What are the 4 ACID properties in Database Management Systems (DBMS)?",
        answer = "1. Atomicity (All or nothing)\n2. Consistency (Maintains schema constraints)\n3. Isolation (Transactions execute independently)\n4. Durability (Committed changes survive system crash)",
        topic = "Database Management Systems",
        box = 2,
        difficulty = "Core Concept"
    ),
    FlashcardItem(
        id = "fc-3",
        question = "Differentiate between TCP and UDP protocols in Computer Networking.",
        answer = "TCP is connection-oriented, reliable (3-way handshake, retransmissions, flow control via sliding window). UDP is connectionless, unreliable, low-overhead, ideal for real-time streaming and DNS queries.",
        topic = "Computer Networks",
        box = 3,
        difficulty = "High Yield"
    ),
    FlashcardItem(
        id = "fc-4",
        question = "What is the difference between Symmetric and Asymmetric Key Encryption?",
        answer = "Symmetric uses a single secret key for encryption & decryption (AES, DES). Asymmetric uses a mathematically linked public-private key pair (RSA, ECC), solving the key exchange problem.",
        topic = "Cybersecurity & IT",
        box = 1,
        difficulty = "Mains Level"
    )
)

val DEFAULT_TASKS = listOf(
    StudyTaskItem(
        id = "task-1",
        title = "Solve 25 MCQs on SQL Normalization (1NF, 2NF, 3NF, BCNF)",
        subject = "DBMS",
        estimatedMinutes = 45,
        isCompleted = false,
        priority = "High"
    ),
    StudyTaskItem(
        id = "task-2",
        title = "Revise SEBI Regulations & ICDR Guidelines (Chapter 3)",
        subject = "Securities Law",
        estimatedMinutes = 60,
        isCompleted = true,
        priority = "High"
    ),
    StudyTaskItem(
        id = "task-3",
        title = "Active Recall Flashcards: OSI vs TCP/IP Protocol Stack",
        subject = "Networking",
        estimatedMinutes = 30,
        isCompleted = false,
        priority = "Medium"
    ),
    StudyTaskItem(
        id = "task-4",
        title = "Read Monthly Financial & Banking Awareness Capsule",
        subject = "General Awareness",
        estimatedMinutes = 40,
        isCompleted = false,
        priority = "Medium"
    )
)

@Serializable
data class QuizQuestion(
    val id: String,
    val prompt: String,
    val options: List<String>,
    val correctOptionIndex: Int,
    val explanation: String,
    val subject: String,
    val citation: String = ""
)

@Serializable
data class QuizItem(
    val id: String,
    val title: String,
    val description: String,
    val subject: String,
    val durationMinutes: Int = 10,
    val questions: List<QuizQuestion>
)

@Serializable
data class QuizAttemptResult(
    val quizId: String,
    val totalQuestions: Int,
    val correctCount: Int,
    val scorePercentage: Double,
    val timeSpentSeconds: Int,
    val answers: Map<Int, Int> = emptyMap()
)

val DEFAULT_QUIZZES = listOf(
    QuizItem(
        id = "quiz-dbms",
        title = "DBMS & Normalization CBT Mock",
        description = "High-yield test covering Boyce-Codd Normal Form, Functional Dependencies, Relational Algebra, and Indexing.",
        subject = "Database Management Systems",
        durationMinutes = 10,
        questions = listOf(
            QuizQuestion(
                id = "dbms-q1",
                prompt = "A relation is in Boyce-Codd Normal Form (BCNF) if and only if for every non-trivial functional dependency X -> Y:",
                options = listOf(
                    "A. Y is a prime attribute",
                    "B. X is a superkey of the relation",
                    "C. X is a primary key and Y is atomic",
                    "D. No transitive dependencies exist"
                ),
                correctOptionIndex = 1,
                explanation = "A relation is in BCNF if for every functional dependency X -> Y, X is a superkey. Unlike 3NF, BCNF does not allow Y to be a prime attribute if X is not a superkey.",
                subject = "DBMS",
                citation = "Silberschatz Database System Concepts, Chapter 8"
            ),
            QuizQuestion(
                id = "dbms-q2",
                prompt = "In transaction processing, the 'Durability' property of ACID guarantees which of the following?",
                options = listOf(
                    "A. All operations in a transaction succeed or all fail",
                    "B. Concurrent transactions do not interfere with each other",
                    "C. Once committed, changes persist even in the event of a power crash",
                    "D. The database remains in a valid schema state before and after execution"
                ),
                correctOptionIndex = 2,
                explanation = "Durability ensures that once a transaction commits, its modifications are permanently recorded in non-volatile storage and will survive system failures.",
                subject = "DBMS",
                citation = "Database Management Systems by Ramakrishnan & Gehrke"
            ),
            QuizQuestion(
                id = "dbms-q3",
                prompt = "Which SQL constraint enforces referential integrity between two relational tables?",
                options = listOf(
                    "A. PRIMARY KEY",
                    "B. UNIQUE KEY",
                    "C. FOREIGN KEY",
                    "D. CHECK CONSTRAINT"
                ),
                correctOptionIndex = 2,
                explanation = "A FOREIGN KEY creates a link between data in two tables, preventing actions that would destroy links and ensuring values in the child table match the parent table.",
                subject = "DBMS",
                citation = "SQL-92 Standard / ISO/IEC 9075"
            ),
            QuizQuestion(
                id = "dbms-q4",
                prompt = "What is the primary operational advantage of a B+ Tree index over a binary search tree in secondary storage databases?",
                options = listOf(
                    "A. B+ trees eliminate all hash collisions completely",
                    "B. High fan-out minimizes disk I/O operations and leaf-level linked lists enable fast range queries",
                    "C. B+ trees require zero memory overhead for parent nodes",
                    "D. B+ trees guarantee constant O(1) retrieval time for all lookups"
                ),
                correctOptionIndex = 1,
                explanation = "Because secondary storage has slow block reads, B+ Trees use a wide branching factor (high fan-out) to keep the tree height low (typically 3-4 levels), minimizing disk seek operations. The sequential linked list at leaf nodes allows fast range scanning.",
                subject = "DBMS",
                citation = "Navathe & Elmasri Fundamentals of Database Systems"
            ),
            QuizQuestion(
                id = "dbms-q5",
                prompt = "Which isolation level in ANSI SQL prevents 'Dirty Reads' and 'Non-Repeatable Reads', but may still experience 'Phantom Reads'?",
                options = listOf(
                    "A. Read Uncommitted",
                    "B. Read Committed",
                    "C. Repeatable Read",
                    "D. Serializable"
                ),
                correctOptionIndex = 2,
                explanation = "Repeatable Read locks rows that are read, preventing dirty reads and non-repeatable reads. However, newly inserted rows matching a range query (phantom rows) can still appear in subsequent queries unless Serializable isolation is used.",
                subject = "DBMS",
                citation = "ANSI SQL-92 Transaction Isolation Levels"
            )
        )
    ),
    QuizItem(
        id = "quiz-networking",
        title = "Networking & OSI Model Assessment",
        description = "Test your grasp on TCP 3-Way Handshake, Subnetting, Transport Layer protocols, and DNS/TLS handshakes.",
        subject = "Computer Networks",
        durationMinutes = 10,
        questions = listOf(
            QuizQuestion(
                id = "net-q1",
                prompt = "During the TCP 3-Way Handshake, which sequence of flags is exchanged between Client and Server?",
                options = listOf(
                    "A. SYN -> ACK -> FIN",
                    "B. SYN -> SYN-ACK -> ACK",
                    "C. ACK -> SYN -> SYN-ACK",
                    "D. PUSH -> ACK -> URG"
                ),
                correctOptionIndex = 1,
                explanation = "The client initiates connection with SYN, the server acknowledges and synchronizes with SYN-ACK, and the client confirms with ACK before payload data transfer begins.",
                subject = "Networking",
                citation = "RFC 793 Transmission Control Protocol"
            ),
            QuizQuestion(
                id = "net-q2",
                prompt = "What is the usable number of host addresses available in an IPv4 network with subnet mask /28 (255.255.255.240)?",
                options = listOf(
                    "A. 16 hosts",
                    "B. 14 hosts",
                    "C. 30 hosts",
                    "D. 12 hosts"
                ),
                correctOptionIndex = 1,
                explanation = "A /28 subnet leaves 4 bits for hosts: 2^4 = 16 total IP addresses. Subtracting 2 (1 for network ID and 1 for broadcast address) yields 14 usable host IPs.",
                subject = "Networking",
                citation = "RFC 1519 Classless Inter-Domain Routing (CIDR)"
            ),
            QuizQuestion(
                id = "net-q3",
                prompt = "Which layer of the OSI 7-Layer Reference Model is responsible for end-to-end flow control, error recovery, and port addressing?",
                options = listOf(
                    "A. Network Layer (Layer 3)",
                    "B. Data Link Layer (Layer 2)",
                    "C. Transport Layer (Layer 4)",
                    "D. Session Layer (Layer 5)"
                ),
                correctOptionIndex = 2,
                explanation = "The Transport Layer (Layer 4, e.g. TCP/UDP) handles end-to-end communication, port addressing (socket binding), segmentation, and flow/congestion control.",
                subject = "Networking",
                citation = "Kurose & Ross Computer Networking: A Top-Down Approach"
            ),
            QuizQuestion(
                id = "net-q4",
                prompt = "In TLS 1.3 cryptographic handshakes, which key exchange mechanism replaced standard RSA key transport to guarantee Perfect Forward Secrecy (PFS)?",
                options = listOf(
                    "A. Triple DES (3DES)",
                    "B. Static Diffie-Hellman",
                    "C. Ephemeral Diffie-Hellman (ECDHE)",
                    "D. MD5 Message Digest"
                ),
                correctOptionIndex = 2,
                explanation = "TLS 1.3 mandatorily requires Ephemeral Diffie-Hellman (ECDHE or DHE), ensuring that each session generates unique disposable keys so compromising a server's private key cannot decrypt past recorded sessions.",
                subject = "Networking",
                citation = "RFC 8446 The Transport Layer Security (TLS) Protocol Version 1.3"
            ),
            QuizQuestion(
                id = "net-q5",
                prompt = "Which protocol uses UDP port 53 for standard name resolution queries and falls back to TCP when response payloads exceed 512 bytes (EDNS0)?",
                options = listOf(
                    "A. DHCP",
                    "B. NTP",
                    "C. DNS",
                    "D. SNMP"
                ),
                correctOptionIndex = 2,
                explanation = "The Domain Name System (DNS) operates on UDP 53 for low-latency queries, but utilizes TCP 53 when responses exceed traditional UDP limits or during zone transfers (AXFR).",
                subject = "Networking",
                citation = "RFC 1035 Domain Names - Implementation and Specification"
            )
        )
    ),
    QuizItem(
        id = "quiz-sebi-law",
        title = "Securities Market & Regulatory Framework",
        description = "SEBI Act 1992, ICDR Regulations, Insider Trading (PIT 2015), and Capital Market infrastructure.",
        subject = "Securities Regulations",
        durationMinutes = 10,
        questions = listOf(
            QuizQuestion(
                id = "law-q1",
                prompt = "Under the SEBI (Prohibition of Insider Trading) Regulations 2015, what does UPSI stand for?",
                options = listOf(
                    "A. Unified Payment Security Interface",
                    "B. Unpublished Price Sensitive Information",
                    "C. Universal Primary Stock Issuance",
                    "D. Underwritten Public Shareholder Interest"
                ),
                correctOptionIndex = 1,
                explanation = "UPSI stands for Unpublished Price Sensitive Information, referring to non-public information relating to a company which upon becoming generally available is likely to materially affect securities prices.",
                subject = "Securities Law",
                citation = "SEBI (PIT) Regulations, 2015 Regulation 2(1)(n)"
            ),
            QuizQuestion(
                id = "law-q2",
                prompt = "The Securities Appellate Tribunal (SAT) is a statutory body established to hear appeals against orders passed by:",
                options = listOf(
                    "A. Only the Reserve Bank of India",
                    "B. SEBI, IRDAI, and PFRDA",
                    "C. Only the National Company Law Tribunal",
                    "D. Ministry of Corporate Affairs exclusively"
                ),
                correctOptionIndex = 1,
                explanation = "SAT hears and disposes of appeals against orders passed by SEBI, the Insurance Regulatory and Development Authority of India (IRDAI), and the Pension Fund Regulatory and Development Authority (PFRDA).",
                subject = "Securities Law",
                citation = "SEBI Act, 1992 Section 15K"
            ),
            QuizQuestion(
                id = "law-q3",
                prompt = "In Indian stock exchanges, the rolling settlement cycle for equity cash market trades is currently:",
                options = listOf(
                    "A. T+3 Days",
                    "B. T+2 Days",
                    "C. T+1 Day (with optional T+0 same day settlement)",
                    "D. T+5 Days"
                ),
                correctOptionIndex = 2,
                explanation = "Indian capital markets successfully transitioned to the T+1 settlement cycle in January 2023, and SEBI introduced a phased beta implementation of T+0 same-day settlement in 2024.",
                subject = "Securities Law",
                citation = "SEBI Circular on T+1 and T+0 Settlement Framework"
            )
        )
    )
)

// ==========================================================
// GEN-Z DAILY STUDY PLAN / EXAM NEWS / DEADLINES
// ==========================================================

@Serializable
data class DailyPlanSession(
    val id: String,
    val timeSlot: String,
    val title: String,
    val subject: String,
    val topic: String = "",
    val durationMinutes: Int = 30,
    val sessionType: String = "concept",
    val isCompleted: Boolean = false
)

@Serializable
data class ExamNewsItem(
    val id: String,
    val title: String,
    val summary: String,
    val source: String,
    val category: String,
    val badge: String = "NEWS",
    val timeAgo: String = "Today",
    val url: String = "",
    val itemType: String = "news", // news | material | paper
    val examTag: String = "Govt Exams"
)

@Serializable
data class ExamDeadlineItem(
    val id: String,
    val examName: String,
    val title: String,
    val dateLabel: String,
    val daysLeft: Int,
    val urgency: String = "medium", // critical | high | medium | low
    val category: String = "Exam",
    val note: String = ""
)

val DEFAULT_DAILY_PLAN = listOf(
    DailyPlanSession(
        id = "plan-1",
        timeSlot = "07:00",
        title = "Active Recall Warm-up: Polity + Economy",
        subject = "Revision",
        topic = "Fundamental Rights & Monetary Policy",
        durationMinutes = 25,
        sessionType = "warmup",
        isCompleted = true
    ),
    DailyPlanSession(
        id = "plan-2",
        timeSlot = "09:30",
        title = "DBMS Normalization Deep Dive (3NF vs BCNF)",
        subject = "DBMS",
        topic = "Functional Dependencies + SQL Joins",
        durationMinutes = 55,
        sessionType = "concept",
        isCompleted = false
    ),
    DailyPlanSession(
        id = "plan-3",
        timeSlot = "12:00",
        title = "Timed CBT Sprint: 20 Mixed MCQs",
        subject = "Mock Test",
        topic = "Negative marking practice",
        durationMinutes = 30,
        sessionType = "practice",
        isCompleted = false
    ),
    DailyPlanSession(
        id = "plan-4",
        timeSlot = "15:30",
        title = "Securities Law: SEBI Act & PIT Regulations",
        subject = "Securities Law",
        topic = "UPSI, Trading Window & SAT Appeals",
        durationMinutes = 45,
        sessionType = "concept",
        isCompleted = false
    ),
    DailyPlanSession(
        id = "plan-5",
        timeSlot = "18:30",
        title = "Networking Rapid Revision: TCP/IP + OSI",
        subject = "Networks",
        topic = "TCP 3-way handshake & subnetting",
        durationMinutes = 40,
        sessionType = "revision",
        isCompleted = false
    )
)

val DEFAULT_EXAM_NEWS = listOf(
    ExamNewsItem(
        id = "news-sebi", 
        title = "SEBI Grade A 2026: Phase I & Phase II IT Stream Pattern Out",
        summary = "Objective Phase I + descriptive Phase II with IT professional knowledge. Focus on securities law, DBMS, networks and current financial affairs.",
        source = "SEBI Official",
        category = "Gov Exam News",
        badge = "🔥 HOT",
        timeAgo = "2h ago",
        url = "https://www.sebi.gov.in/careers.html",
        itemType = "news",
        examTag = "SEBI Grade A"
    ),
    ExamNewsItem(
        id = "material-dbms",
        title = "DBMS Normalization One-Page Revision Sheet (1NF → BCNF)",
        summary = "Candidate keys, partial vs transitive dependencies, and BCNF exam traps explained with quick examples for IT officer papers.",
        source = "Pariksha Study Desk",
        category = "Study Material",
        badge = "📘 MATERIAL",
        timeAgo = "Today",
        url = "https://nptel.ac.in/courses/106105175",
        itemType = "material",
        examTag = "IT Officer"
    ),
    ExamNewsItem(
        id = "paper-rbi",
        title = "RBI Grade B Phase I Previous Year Paper + Answer Key",
        summary = "Full-length memory-based paper covering General Awareness, English, Quant and Reasoning with detailed solutions.",
        source = "RBI PYQ Archive",
        category = "Previous Papers",
        badge = "📝 PYQ",
        timeAgo = "1d ago",
        url = "https://www.rbi.org.in/Scripts/BS_Careers.aspx",
        itemType = "paper",
        examTag = "RBI Grade B"
    ),
    ExamNewsItem(
        id = "news-upsc",
        title = "UPSC CSE Prelims 2026: CSAT Qualifying Strategy That Works",
        summary = "Clear CSAT with a 2-minute-per-question cap. Practise comprehension and basic numeracy daily without neglecting GS.",
        source = "UPSC Official",
        category = "Gov Exam News",
        badge = "⚡ TRENDING",
        timeAgo = "5h ago",
        url = "https://www.upsc.gov.in/",
        itemType = "news",
        examTag = "UPSC CSE"
    ),
    ExamNewsItem(
        id = "material-rbi",
        title = "Monetary Policy & RBI Instruments Capsule",
        summary = "Repo, reverse repo, CRR, SLR, MSF, OMO and the liquidity adjustment facility corridor in crisp bullet points.",
        source = "RBI Publications",
        category = "Study Material",
        badge = "📘 CAPSULE",
        timeAgo = "Today",
        url = "https://www.rbi.org.in/FinancialEducation/Home.aspx",
        itemType = "material",
        examTag = "RBI Grade B"
    ),
    ExamNewsItem(
        id = "paper-ibps",
        title = "IBPS SO IT Officer Scale-I Professional Knowledge PYQ",
        summary = "Previous year questions on DBMS, Operating Systems, Networks, Software Engineering and Web Technologies.",
        source = "IBPS PYQ Archive",
        category = "Previous Papers",
        badge = "📝 PYQ",
        timeAgo = "2d ago",
        url = "https://www.ibps.in/",
        itemType = "paper",
        examTag = "IBPS SO"
    ),
    ExamNewsItem(
        id = "news-ssc",
        title = "SSC CGL Tier I Shift-Wise Paper Analysis & Expected Cutoff",
        summary = "Balance speed and accuracy across the four sections. Attempt easy Quant and Reasoning sets first for maximum score.",
        source = "SSC Official",
        category = "Gov Exam News",
        badge = "🎯 ANALYSIS",
        timeAgo = "1d ago",
        url = "https://ssc.gov.in/",
        itemType = "news",
        examTag = "SSC CGL"
    ),
    ExamNewsItem(
        id = "material-polity",
        title = "Polity Quick Notes: Fundamental Rights & DPSP Mapping",
        summary = "Article-wise chart, landmark amendments, writ jurisdiction and directive principles for fast revision.",
        source = "Pariksha Study Desk",
        category = "Study Material",
        badge = "📘 NOTES",
        timeAgo = "Today",
        url = "https://www.upsc.gov.in/",
        itemType = "material",
        examTag = "UPSC CSE"
    )
)

val DEFAULT_EXAM_DEADLINES = listOf(
    ExamDeadlineItem(
        id = "deadline-1",
        examName = "SEBI Grade A",
        title = "Phase I CBT Admit Card",
        dateLabel = "In 5 days",
        daysLeft = 5,
        urgency = "critical",
        category = "Admit Card",
        note = "Download and check exam centre details"
    ),
    ExamDeadlineItem(
        id = "deadline-2",
        examName = "RBI Grade B",
        title = "Phase I Objective Test",
        dateLabel = "In 12 days",
        daysLeft = 12,
        urgency = "high",
        category = "Exam",
        note = "2 full-length mocks left in planner"
    ),
    ExamDeadlineItem(
        id = "deadline-3",
        examName = "IBPS SO",
        title = "Prelims Exam Window",
        dateLabel = "In 21 days",
        daysLeft = 21,
        urgency = "medium",
        category = "Exam",
        note = "Focus: Professional Knowledge + Reasoning"
    ),
    ExamDeadlineItem(
        id = "deadline-4",
        examName = "SSC CGL",
        title = "Tier I Exam Date",
        dateLabel = "In 34 days",
        daysLeft = 34,
        urgency = "low",
        category = "Exam",
        note = "Daily Quant + English sectional tests"
    )
)

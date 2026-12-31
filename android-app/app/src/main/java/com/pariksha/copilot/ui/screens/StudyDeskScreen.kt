package com.pariksha.copilot.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.pariksha.copilot.AppUiState
import com.pariksha.copilot.data.DailyPlanSession
import com.pariksha.copilot.data.ExamDeadlineItem
import com.pariksha.copilot.data.ExamNewsItem
import com.pariksha.copilot.data.StudyTaskItem
import com.pariksha.copilot.ui.theme.*

@Composable
fun StudyDeskScreen(
    uiState: AppUiState,
    onToggleTask: (String) -> Unit,
    onAddTask: (String, String, Int, String) -> Unit = { _, _, _, _ -> },
    onLaunchChatWithPrompt: (String) -> Unit,
    onNavigateToFlashcards: () -> Unit,
    onNavigateToQuiz: () -> Unit = {},
    onToggleDailySession: (String) -> Unit = {},
    onRefreshNews: () -> Unit = {}
) {
    val completedTasks = uiState.tasks.count { it.isCompleted }
    val totalTasks = uiState.tasks.size
    val taskPercent = if (totalTasks > 0) completedTasks.toFloat() / totalTasks.toFloat() else 0f

    val completedSessions = uiState.dailyPlanSessions.count { it.isCompleted }
    val totalSessions = uiState.dailyPlanSessions.size
    val dailyPercent = if (totalSessions > 0) completedSessions.toFloat() / totalSessions.toFloat() else 0f

    var showAddTaskDialog by remember { mutableStateOf(false) }
    var selectedNewsFilter by remember { mutableStateOf("all") }

    val filteredNews = remember(uiState.examNewsFeed, selectedNewsFilter) {
        when (selectedNewsFilter) {
            "news" -> uiState.examNewsFeed.filter { it.itemType == "news" }
            "material" -> uiState.examNewsFeed.filter { it.itemType == "material" }
            "paper" -> uiState.examNewsFeed.filter { it.itemType == "paper" }
            else -> uiState.examNewsFeed
        }
    }

    val nextDeadline = uiState.examDeadlines.minByOrNull { it.daysLeft }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(
                Brush.verticalGradient(
                    colors = listOf(Obsidian, ObsidianElevated, Obsidian)
                )
            ),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // 1. Gen-Z Hero Card with streak + deadline
        item(key = "hero") {
            GenZHeroCard(
                uiState = uiState,
                completedSessions = completedSessions,
                totalSessions = totalSessions,
                nextDeadline = nextDeadline
            )
        }

        // 2. Today's Daily Study Plan header
        item(key = "daily-plan-header") {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.Bottom
            ) {
                Column {
                    Text(
                        "Today's Study Plan",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.ExtraBold,
                        color = TextPrimary
                    )
                    Text(
                        "$completedSessions of $totalSessions sprints done • ${(dailyPercent * 100).toInt()}%",
                        style = MaterialTheme.typography.labelSmall,
                        color = TextSecondary
                    )
                }
                Surface(
                    shape = RoundedCornerShape(50),
                    color = NeonLime.copy(alpha = 0.14f),
                    border = BorderStroke(1.dp, NeonLime.copy(alpha = 0.4f))
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Icon(Icons.Default.Bolt, "Streak", tint = NeonLime, modifier = Modifier.size(14.dp))
                        Text(
                            "${uiState.streakDays} day streak",
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = FontWeight.Bold,
                            color = NeonLime
                        )
                    }
                }
            }
        }

        item(key = "daily-progress") {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(9.dp)
                        .clip(RoundedCornerShape(50))
                        .background(ObsidianBorder)
                ) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(dailyPercent.coerceIn(0f, 1f))
                            .height(9.dp)
                            .clip(RoundedCornerShape(50))
                            .background(
                                Brush.horizontalGradient(
                                    listOf(ElectricViolet, CyberCyan, NeonLime)
                                )
                            )
                    )
                }
            }
        }

        items(uiState.dailyPlanSessions, key = { "session-${it.id}" }) { session ->
            DailySessionCard(
                session = session,
                onClick = { onToggleDailySession(session.id) }
            )
        }

        // 3. Deadline Countdown Cards
        item(key = "deadlines-header") {
            SectionHeader(
                title = "Exam Deadline Radar",
                subtitle = "Don't let important dates sneak up on you",
                accent = Rose500
            )
        }

        item(key = "deadlines-row") {
            LazyRow(
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                contentPadding = PaddingValues(end = 4.dp)
            ) {
                items(uiState.examDeadlines, key = { it.id }) { deadline ->
                    DeadlineRadarCard(deadline)
                }
            }
        }

        // 4. Exam News / Study Material / Papers Feed
        item(key = "news-header") {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            "Exam Papers & Gov News",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.ExtraBold,
                            color = TextPrimary
                        )
                        Text(
                            "Fresh feeds, free study material & PYQs",
                            style = MaterialTheme.typography.labelSmall,
                            color = TextSecondary
                        )
                    }
                    Surface(
                        onClick = onRefreshNews,
                        shape = CircleShape,
                        color = ElectricViolet.copy(alpha = 0.16f),
                        border = BorderStroke(1.dp, ElectricViolet.copy(alpha = 0.45f))
                    ) {
                        Icon(
                            Icons.Default.Refresh,
                            contentDescription = "Refresh news",
                            tint = ElectricVioletLight,
                            modifier = Modifier
                                .padding(8.dp)
                                .size(18.dp)
                        )
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    val filters = listOf(
                        "all" to "✨ All",
                        "news" to "🔥 News",
                        "material" to "📘 Material",
                        "paper" to "📝 Papers"
                    )
                    filters.forEach { (key, label) ->
                        val selected = selectedNewsFilter == key
                        Surface(
                            onClick = { selectedNewsFilter = key },
                            shape = RoundedCornerShape(50),
                            color = if (selected) ElectricViolet.copy(alpha = 0.22f) else ObsidianCard,
                            border = BorderStroke(
                                1.dp,
                                if (selected) ElectricViolet else ObsidianBorder
                            )
                        ) {
                            Text(
                                text = label,
                                modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                color = if (selected) ElectricVioletLight else TextSecondary
                            )
                        }
                    }
                }
            }
        }

        items(filteredNews, key = { "feed-${it.id}" }) { news ->
            NewsFeedCard(news)
        }

        // 5. Quick Launch: CBT Mock + Flashcards
        item(key = "quick-launch") {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                QuickLaunchCard(
                    modifier = Modifier.weight(1f),
                    title = "CBT Mocks",
                    subtitle = "${uiState.quizzes.size} timed papers",
                    icon = Icons.Default.Timer,
                    accent = CyberCyan,
                    onClick = onNavigateToQuiz
                )
                QuickLaunchCard(
                    modifier = Modifier.weight(1f),
                    title = "Flashcards",
                    subtitle = "${uiState.flashcards.size} active recall",
                    icon = Icons.Default.Style,
                    accent = ElectricViolet,
                    onClick = onNavigateToFlashcards
                )
            }
        }

        // 6. Personal Study Tasks
        item(key = "tasks-header") {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text(
                        "My Study Tasks",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.ExtraBold,
                        color = TextPrimary
                    )
                    Text(
                        "$completedTasks/$totalTasks done • ${(taskPercent * 100).toInt()}%",
                        style = MaterialTheme.typography.labelSmall,
                        color = TextSecondary
                    )
                }
                Surface(
                    onClick = { showAddTaskDialog = true },
                    shape = RoundedCornerShape(50),
                    color = CyberCyan.copy(alpha = 0.16f),
                    border = BorderStroke(1.dp, CyberCyan.copy(alpha = 0.4f))
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Icon(Icons.Default.Add, "Add task", tint = CyberCyanLight, modifier = Modifier.size(16.dp))
                        Text(
                            "Add Task",
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = FontWeight.Bold,
                            color = CyberCyanLight
                        )
                    }
                }
            }
        }

        items(uiState.tasks, key = { it.id }) { task ->
            TaskCard(task = task, onToggle = { onToggleTask(task.id) })
        }

        // 7. AI Prompt Ideas
        item(key = "prompts") {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                SectionHeader(
                    title = "Ask AI Tutor",
                    subtitle = "One-tap high-yield prompts for ${uiState.targetExamLabel}",
                    accent = ElectricViolet
                )

                val prompts = listOf(
                    "📋 Draft a high-yield 30-day study strategy for ${uiState.targetExamLabel}",
                    "📝 Quiz me on Top 10 most recurring concepts for ${uiState.targetExamLabel}",
                    "🧠 Explain SQL Joins vs Subqueries with exam mnemonics"
                )

                prompts.forEach { prompt ->
                    Surface(
                        onClick = { onLaunchChatWithPrompt(prompt.substringAfter(" ")) },
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(16.dp),
                        color = ObsidianCard,
                        border = BorderStroke(1.dp, ObsidianBorder)
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(horizontal = 14.dp, vertical = 12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                text = prompt,
                                style = MaterialTheme.typography.bodySmall,
                                color = TextPrimary,
                                modifier = Modifier.weight(1f)
                            )
                            Spacer(Modifier.width(8.dp))
                            Icon(
                                Icons.Default.ArrowForward,
                                "Open in AI Tutor",
                                tint = ElectricVioletLight,
                                modifier = Modifier.size(16.dp)
                            )
                        }
                    }
                }
            }
        }
    }

    if (showAddTaskDialog) {
        AddTaskDialog(
            onDismiss = { showAddTaskDialog = false },
            onConfirm = { title, subject, minutes ->
                onAddTask(title, subject, minutes, "High")
                showAddTaskDialog = false
            }
        )
    }
}

@Composable
private fun GenZHeroCard(
    uiState: AppUiState,
    completedSessions: Int,
    totalSessions: Int,
    nextDeadline: ExamDeadlineItem?
) {
    val shape = RoundedCornerShape(28.dp)
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .clip(shape)
            .background(
                Brush.linearGradient(
                    colors = listOf(
                        ElectricViolet.copy(alpha = 0.32f),
                        CyberCyan.copy(alpha = 0.16f),
                        ObsidianCard
                    )
                )
            )
            .border(
                1.dp,
                Brush.linearGradient(
                    listOf(
                        ElectricViolet.copy(alpha = 0.75f),
                        CyberCyan.copy(alpha = 0.55f),
                        NeonLime.copy(alpha = 0.35f)
                    )
                ),
                shape
            )
            .padding(18.dp)
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Box(
                        modifier = Modifier
                            .size(48.dp)
                            .clip(CircleShape)
                            .background(
                                Brush.linearGradient(
                                    listOf(ElectricViolet, CyberCyan)
                                )
                            ),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            text = if (uiState.userName.isNotBlank()) uiState.userName.take(2).uppercase() else "AR",
                            color = Obsidian,
                            fontWeight = FontWeight.Black,
                            fontSize = 17.sp
                        )
                    }
                    Column {
                        Text(
                            text = "Hey, ${if (uiState.userName.isNotBlank()) uiState.userName.substringBefore(" ") else "Aspirant"} ⚡",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.ExtraBold,
                            color = TextPrimary
                        )
                        Text(
                            text = uiState.userEmail.ifBlank { "aspirant@pariksha.gov" },
                            style = MaterialTheme.typography.labelSmall,
                            color = TextSecondary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }

                Surface(
                    shape = RoundedCornerShape(50),
                    color = Obsidian.copy(alpha = 0.55f),
                    border = BorderStroke(1.dp, Color(0xFF06B6D4).copy(alpha = 0.45f))
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Icon(Icons.Default.Flag, "Target", tint = CyberCyanLight, modifier = Modifier.size(14.dp))
                        Text(
                            "TARGET",
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = FontWeight.Bold,
                            color = CyberCyanLight
                        )
                    }
                }
            }

            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(14.dp),
                color = Obsidian.copy(alpha = 0.45f),
                border = BorderStroke(1.dp, ElectricViolet.copy(alpha = 0.25f))
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(Icons.Default.School, "Exam", tint = ElectricVioletLight, modifier = Modifier.size(18.dp))
                    Text(
                        text = uiState.selectedExams.joinToString(" • "),
                        style = MaterialTheme.typography.bodyMedium,
                        fontWeight = FontWeight.SemiBold,
                        color = TextPrimary,
                        maxLines = 3,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                // Streak Card
                Surface(
                    modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(18.dp),
                    color = NeonLime.copy(alpha = 0.12f),
                    border = BorderStroke(1.dp, NeonLime.copy(alpha = 0.42f))
                ) {
                    Column(
                        modifier = Modifier.padding(12.dp),
                        verticalArrangement = Arrangement.spacedBy(2.dp)
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Icon(Icons.Default.LocalFireDepartment, "Streak", tint = NeonLime, modifier = Modifier.size(16.dp))
                            Text(
                                "STUDY STREAK",
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.Bold,
                                color = NeonLime.copy(alpha = 0.9f),
                                fontSize = 9.sp
                            )
                        }
                        Text(
                            text = "${uiState.streakDays} days",
                            style = MaterialTheme.typography.titleLarge,
                            fontWeight = FontWeight.Black,
                            color = NeonLime
                        )
                        Text(
                            "Keep the fire alive 🔥",
                            style = MaterialTheme.typography.labelSmall,
                            color = TextSecondary,
                            fontSize = 9.sp
                        )
                    }
                }

                // Next Deadline Card
                val urgencyColor = when (nextDeadline?.urgency) {
                    "critical" -> Rose500
                    "high" -> ElectricVioletLight
                    "medium" -> CyberCyanLight
                    else -> NeonLime
                }
                Surface(
                    modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(18.dp),
                    color = urgencyColor.copy(alpha = 0.12f),
                    border = BorderStroke(1.dp, urgencyColor.copy(alpha = 0.42f))
                ) {
                    Column(
                        modifier = Modifier.padding(12.dp),
                        verticalArrangement = Arrangement.spacedBy(2.dp)
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Icon(Icons.Default.Event, "Deadline", tint = urgencyColor, modifier = Modifier.size(15.dp))
                            Text(
                                "NEXT DEADLINE",
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.Bold,
                                color = urgencyColor.copy(alpha = 0.9f),
                                fontSize = 9.sp
                            )
                        }
                        Text(
                            text = if (nextDeadline != null) "${nextDeadline.daysLeft}d left" else "All clear",
                            style = MaterialTheme.typography.titleLarge,
                            fontWeight = FontWeight.Black,
                            color = urgencyColor
                        )
                        Text(
                            text = nextDeadline?.let { "${it.examName} • ${it.title}" } ?: "No upcoming deadlines",
                            style = MaterialTheme.typography.labelSmall,
                            color = TextSecondary,
                            fontSize = 9.sp,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Surface(
                        shape = RoundedCornerShape(50),
                        color = Obsidian.copy(alpha = 0.5f),
                        border = BorderStroke(1.dp, ObsidianMuted)
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp)
                        ) {
                            Icon(Icons.Default.Alarm, "Alarm", tint = CyberCyanLight, modifier = Modifier.size(13.dp))
                            Text(
                                "12:00 PM Study Alarm ON",
                                style = MaterialTheme.typography.labelSmall,
                                color = TextSecondary,
                                fontSize = 9.sp,
                                fontWeight = FontWeight.SemiBold
                            )
                        }
                    }
                    Surface(
                        shape = RoundedCornerShape(50),
                        color = Obsidian.copy(alpha = 0.5f),
                        border = BorderStroke(1.dp, ObsidianMuted)
                    ) {
                        Text(
                            text = "${uiState.dailyHours}h daily goal",
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = ElectricVioletLight,
                            fontSize = 9.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                }
                Text(
                    text = "$completedSessions/$totalSessions done",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.Bold,
                    color = NeonLime
                )
            }
        }
    }
}

@Composable
private fun DailySessionCard(
    session: DailyPlanSession,
    onClick: () -> Unit
) {
    val accent = sessionAccent(session.subject)
    Card(
        onClick = onClick,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(
            containerColor = if (session.isCompleted) ObsidianCard.copy(alpha = 0.55f) else ObsidianCard
        ),
        border = BorderStroke(
            1.dp,
            if (session.isCompleted) NeonLime.copy(alpha = 0.35f) else accent.copy(alpha = 0.25f)
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Surface(
                    shape = RoundedCornerShape(10.dp),
                    color = accent.copy(alpha = 0.16f),
                    border = BorderStroke(1.dp, accent.copy(alpha = 0.35f))
                ) {
                    Text(
                        text = session.timeSlot,
                        modifier = Modifier.padding(horizontal = 7.dp, vertical = 4.dp),
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.Bold,
                        color = accent,
                        fontSize = 10.sp
                    )
                }
                Text(
                    "${session.durationMinutes}m",
                    style = MaterialTheme.typography.labelSmall,
                    color = TextMuted,
                    fontSize = 9.sp
                )
            }

            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(
                    text = session.title,
                    style = MaterialTheme.typography.bodyMedium,
                    fontWeight = FontWeight.SemiBold,
                    color = if (session.isCompleted) TextMuted else TextPrimary,
                    textDecoration = if (session.isCompleted) TextDecoration.LineThrough else TextDecoration.None,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis
                )
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Surface(
                        shape = RoundedCornerShape(6.dp),
                        color = accent.copy(alpha = 0.14f)
                    ) {
                        Text(
                            session.subject,
                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = accent,
                            fontSize = 9.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                    Surface(
                        shape = RoundedCornerShape(6.dp),
                        color = ObsidianMuted
                    ) {
                        Text(
                            session.sessionType.uppercase(),
                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = TextSecondary,
                            fontSize = 9.sp
                        )
                    }
                }
            }

            Box(
                modifier = Modifier
                    .size(28.dp)
                    .clip(CircleShape)
                    .background(
                        if (session.isCompleted) NeonLime else Color.Transparent
                    )
                    .border(
                        1.5.dp,
                        if (session.isCompleted) NeonLime else Slate600,
                        CircleShape
                    ),
                contentAlignment = Alignment.Center
            ) {
                if (session.isCompleted) {
                    Icon(
                        Icons.Default.Check,
                        contentDescription = "Completed",
                        tint = Obsidian,
                        modifier = Modifier.size(17.dp)
                    )
                }
            }
        }
    }
}

@Composable
private fun DeadlineRadarCard(deadline: ExamDeadlineItem) {
    val accent = when (deadline.urgency) {
        "critical" -> Rose500
        "high" -> ElectricVioletLight
        "medium" -> CyberCyanLight
        else -> NeonLime
    }
    val label = when (deadline.urgency) {
        "critical" -> "CRITICAL"
        "high" -> "UPCOMING"
        "medium" -> "ON RADAR"
        else -> "PLAN AHEAD"
    }
    Card(
        modifier = Modifier.width(204.dp),
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.cardColors(containerColor = ObsidianCard),
        border = BorderStroke(1.dp, accent.copy(alpha = 0.42f))
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Surface(
                    shape = RoundedCornerShape(50),
                    color = accent.copy(alpha = 0.16f)
                ) {
                    Text(
                        label,
                        modifier = Modifier.padding(horizontal = 7.dp, vertical = 3.dp),
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.Bold,
                        color = accent,
                        fontSize = 8.sp
                    )
                }
                Text(
                    if (deadline.daysLeft == 0) "TODAY" else "${deadline.daysLeft}d",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Black,
                    color = accent
                )
            }
            Text(
                deadline.examName,
                style = MaterialTheme.typography.labelSmall,
                fontWeight = FontWeight.Bold,
                color = CyberCyanLight,
                fontSize = 10.sp
            )
            Text(
                deadline.title,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                color = TextPrimary,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                deadline.dateLabel,
                style = MaterialTheme.typography.labelSmall,
                color = TextSecondary,
                fontSize = 10.sp
            )
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(4.dp)
                    .clip(RoundedCornerShape(50))
                    .background(ObsidianBorder)
            ) {
                val fraction = (1f - (deadline.daysLeft / 60f)).coerceIn(0.08f, 1f)
                Box(
                    modifier = Modifier
                        .fillMaxWidth(fraction)
                        .height(4.dp)
                        .clip(RoundedCornerShape(50))
                        .background(accent)
                )
            }
        }
    }
}

@Composable
private fun NewsFeedCard(news: ExamNewsItem) {
    val uriHandler = LocalUriHandler.current
    val accent = when (news.itemType) {
        "material" -> CyberCyan
        "paper" -> NeonLime
        else -> ElectricViolet
    }
    Card(
        onClick = {
            if (news.url.isNotBlank()) {
                runCatching { uriHandler.openUri(news.url) }
            }
        },
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = ObsidianCard),
        border = BorderStroke(1.dp, accent.copy(alpha = 0.2f))
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Surface(
                        shape = RoundedCornerShape(50),
                        color = accent.copy(alpha = 0.18f),
                        border = BorderStroke(1.dp, accent.copy(alpha = 0.38f))
                    ) {
                        Text(
                            news.badge,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = FontWeight.ExtraBold,
                            color = accent,
                            fontSize = 9.sp
                        )
                    }
                    Text(
                        news.source,
                        style = MaterialTheme.typography.labelSmall,
                        color = TextSecondary,
                        fontSize = 10.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
                Text(
                    news.timeAgo,
                    style = MaterialTheme.typography.labelSmall,
                    color = TextMuted,
                    fontSize = 9.sp
                )
            }
            Text(
                news.title,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Bold,
                color = TextPrimary,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                news.summary,
                style = MaterialTheme.typography.bodySmall,
                color = TextSecondary,
                maxLines = 3,
                overflow = TextOverflow.Ellipsis,
                lineHeight = 17.sp
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Surface(
                    shape = RoundedCornerShape(6.dp),
                    color = ObsidianMuted
                ) {
                    Text(
                        news.examTag,
                        modifier = Modifier.padding(horizontal = 7.dp, vertical = 2.dp),
                        style = MaterialTheme.typography.labelSmall,
                        color = Color(0xFF06B6D4),
                        fontSize = 9.sp,
                        fontWeight = FontWeight.SemiBold
                    )
                }
                Text(
                    "Open ↗",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.Bold,
                    color = accent,
                    fontSize = 10.sp
                )
            }
        }
    }
}

@Composable
private fun QuickLaunchCard(
    modifier: Modifier = Modifier,
    title: String,
    subtitle: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    accent: Color,
    onClick: () -> Unit
) {
    Card(
        onClick = onClick,
        modifier = modifier,
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = ObsidianCard),
        border = BorderStroke(1.dp, accent.copy(alpha = 0.3f))
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Box(
                modifier = Modifier
                    .size(38.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .background(accent.copy(alpha = 0.16f)),
                contentAlignment = Alignment.Center
            ) {
                Icon(icon, title, tint = accent, modifier = Modifier.size(21.dp))
            }
            Text(
                title,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Bold,
                color = TextPrimary
            )
            Text(
                subtitle,
                style = MaterialTheme.typography.labelSmall,
                color = TextSecondary,
                fontSize = 10.sp
            )
        }
    }
}

@Composable
private fun SectionHeader(title: String, subtitle: String, accent: Color) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Box(
            modifier = Modifier
                .width(4.dp)
                .height(34.dp)
                .clip(RoundedCornerShape(50))
                .background(accent)
        )
        Column {
            Text(
                title,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.ExtraBold,
                color = TextPrimary
            )
            Text(
                subtitle,
                style = MaterialTheme.typography.labelSmall,
                color = TextSecondary
            )
        }
    }
}

private fun sessionAccent(subject: String): Color {
    val lower = subject.lowercase()
    return when {
        lower.contains("dbms") || lower.contains("sql") -> ElectricViolet
        lower.contains("law") || lower.contains("sebi") -> NeonLime
        lower.contains("network") || lower.contains("current") -> CyberCyan
        lower.contains("mock") || lower.contains("test") -> Rose400
        lower.contains("reason") || lower.contains("quant") -> ElectricVioletLight
        else -> CyberCyanLight
    }
}

@Composable
private fun TaskCard(
    task: StudyTaskItem,
    onToggle: () -> Unit
) {
    Card(
        onClick = onToggle,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(
            containerColor = if (task.isCompleted) ObsidianCard.copy(alpha = 0.55f) else ObsidianCard
        ),
        border = BorderStroke(
            1.dp,
            if (task.isCompleted) NeonLime.copy(alpha = 0.3f) else ObsidianBorder
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Checkbox(
                checked = task.isCompleted,
                onCheckedChange = { onToggle() },
                colors = CheckboxDefaults.colors(
                    checkedColor = NeonLime,
                    checkmarkColor = Obsidian,
                    uncheckedColor = Slate600
                )
            )

            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = task.title,
                    style = MaterialTheme.typography.bodyMedium,
                    fontWeight = FontWeight.Medium,
                    color = if (task.isCompleted) TextMuted else TextPrimary,
                    textDecoration = if (task.isCompleted) TextDecoration.LineThrough else TextDecoration.None
                )
                Spacer(Modifier.height(5.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Surface(
                        color = CyberCyan.copy(alpha = 0.14f),
                        shape = RoundedCornerShape(6.dp)
                    ) {
                        Text(
                            text = task.subject,
                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = CyberCyanLight,
                            fontSize = 10.sp
                        )
                    }
                    Surface(
                        color = if (task.priority == "High") Rose500.copy(alpha = 0.14f) else ElectricViolet.copy(alpha = 0.14f),
                        shape = RoundedCornerShape(6.dp)
                    ) {
                        Text(
                            text = "${task.estimatedMinutes} mins • ${task.priority}",
                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = if (task.priority == "High") Rose400 else ElectricVioletLight,
                            fontSize = 10.sp
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun AddTaskDialog(
    onDismiss: () -> Unit,
    onConfirm: (String, String, Int) -> Unit
) {
    var title by remember { mutableStateOf("") }
    var subject by remember { mutableStateOf("DBMS") }
    var minutesText by remember { mutableStateOf("30") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Add Study Task", fontWeight = FontWeight.Bold, color = TextPrimary) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                OutlinedTextField(
                    value = title,
                    onValueChange = { title = it },
                    label = { Text("Task Description") },
                    placeholder = { Text("e.g. Revise Distributed Systems") },
                    singleLine = true,
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                        focusedBorderColor = ElectricViolet,
                        unfocusedBorderColor = ObsidianBorder
                    ),
                    modifier = Modifier.fillMaxWidth()
                )

                Text("Subject Area", style = MaterialTheme.typography.labelSmall, color = TextSecondary)
                Row(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    listOf("DBMS", "Networks", "Securities", "Quant").forEach { subj ->
                        FilterChip(
                            selected = subject == subj,
                            onClick = { subject = subj },
                            label = { Text(subj, fontSize = 10.sp) }
                        )
                    }
                }

                OutlinedTextField(
                    value = minutesText,
                    onValueChange = { str -> minutesText = str.filter { it.isDigit() } },
                    label = { Text("Duration (Minutes)") },
                    singleLine = true,
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                        focusedBorderColor = ElectricViolet,
                        unfocusedBorderColor = ObsidianBorder
                    ),
                    modifier = Modifier.fillMaxWidth()
                )
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    if (title.isNotBlank()) {
                        onConfirm(title.trim(), subject, minutesText.toIntOrNull() ?: 30)
                    }
                },
                colors = ButtonDefaults.buttonColors(containerColor = ElectricViolet),
                shape = RoundedCornerShape(12.dp)
            ) {
                Text("Add Task", color = Color.White, fontWeight = FontWeight.Bold)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("Cancel", color = TextSecondary)
            }
        },
        containerColor = ObsidianCard,
        tonalElevation = 6.dp
    )
}

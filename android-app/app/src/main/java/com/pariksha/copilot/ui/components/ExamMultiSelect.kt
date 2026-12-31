package com.pariksha.copilot.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.pariksha.copilot.data.EXAM_OPTIONS
import com.pariksha.copilot.ui.theme.Amber500
import com.pariksha.copilot.ui.theme.Slate200
import com.pariksha.copilot.ui.theme.Slate700
import com.pariksha.copilot.ui.theme.Slate950

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ExamMultiSelectChips(
    selectedExams: List<String>,
    onToggleExam: (String) -> Unit,
    modifier: Modifier = Modifier,
    accent: Color = Amber500,
    compact: Boolean = false
) {
    FlowRow(
        modifier = modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        EXAM_OPTIONS.forEach { exam ->
            val selected = exam in selectedExams
            Surface(
                onClick = { onToggleExam(exam) },
                shape = RoundedCornerShape(50),
                color = if (selected) accent.copy(alpha = 0.22f) else Slate950,
                border = BorderStroke(1.dp, if (selected) accent else Slate700)
            ) {
                Row(
                    modifier = Modifier.padding(
                        horizontal = if (compact) 10.dp else 12.dp,
                        vertical = if (compact) 6.dp else 8.dp
                    ),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    if (selected) {
                        Icon(
                            Icons.Default.Check,
                            contentDescription = "Selected",
                            tint = accent,
                            modifier = Modifier.size(if (compact) 12.dp else 14.dp)
                        )
                    }
                    Text(
                        text = exam,
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                        color = if (selected) accent else Slate200
                    )
                }
            }
        }
    }
}

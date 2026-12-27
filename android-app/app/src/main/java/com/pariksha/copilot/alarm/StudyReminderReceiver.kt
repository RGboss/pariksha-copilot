package com.pariksha.copilot.alarm

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.pariksha.copilot.MainActivity
import com.pariksha.copilot.R

/**
 * Fires at 12:00 PM every day and posts a high-priority study reminder notification.
 */
class StudyReminderReceiver : BroadcastReceiver() {

    override fun onReceive(context: Context, intent: Intent?) {
        createNotificationChannel(context)

        val launchIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val contentIntent = PendingIntent.getActivity(
            context,
            1201,
            launchIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) PendingIntent.FLAG_IMMUTABLE else 0
        )

        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle("⏰ 12 PM Study Sprint!")
            .setContentText("Time to start studying — open your daily plan and keep the streak alive 🔥")
            .setStyle(
                NotificationCompat.BigTextStyle().bigText(
                    "It's 12:00 PM! Open Pariksha Copilot, finish your daily study plan sprint and protect your streak. You've got this! 🚀"
                )
            )
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setCategory(NotificationCompat.CATEGORY_REMINDER)
            .setAutoCancel(true)
            .setContentIntent(contentIntent)
            .build()

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val granted = ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) {
                // Permission not granted yet; reschedule silently so it works once enabled.
                StudyAlarmScheduler.scheduleDailyStudyAlarm(context)
                return
            }
        }

        try {
            NotificationManagerCompat.from(context).notify(NOTIFICATION_ID, notification)
        } catch (_: SecurityException) {
            // Ignore if notification permission is revoked between check and notify.
        }

        // Ensure tomorrow's 12:00 PM alarm stays scheduled.
        StudyAlarmScheduler.scheduleDailyStudyAlarm(context)
    }

    companion object {
        const val CHANNEL_ID = "daily_study_reminder"
        const val CHANNEL_NAME = "Daily Study Reminder"
        const val NOTIFICATION_ID = 1200

        fun createNotificationChannel(context: Context) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
                if (manager.getNotificationChannel(CHANNEL_ID) != null) return
                val channel = NotificationChannel(
                    CHANNEL_ID,
                    CHANNEL_NAME,
                    NotificationManager.IMPORTANCE_HIGH
                ).apply {
                    description = "Daily 12:00 PM reminder to start your study session"
                    enableVibration(true)
                }
                manager.createNotificationChannel(channel)
            }
        }
    }
}

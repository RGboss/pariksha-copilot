package com.pariksha.copilot.alarm

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * Re-schedules the daily 12:00 PM study alarm after device reboot or app update.
 */
class BootCompletedReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val action = intent?.action ?: return
        if (action == Intent.ACTION_BOOT_COMPLETED || action == Intent.ACTION_MY_PACKAGE_REPLACED) {
            StudyReminderReceiver.createNotificationChannel(context)
            StudyAlarmScheduler.scheduleDailyStudyAlarm(context)
        }
    }
}

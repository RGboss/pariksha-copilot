package com.pariksha.copilot

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import com.pariksha.copilot.alarm.StudyAlarmScheduler
import com.pariksha.copilot.alarm.StudyReminderReceiver
import com.pariksha.copilot.network.EmbeddedHttpServer
import com.pariksha.copilot.ui.theme.ParikshaTheme

class MainActivity : ComponentActivity() {

    private var embeddedServer: EmbeddedHttpServer? = null

    private val notificationPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            StudyReminderReceiver.createNotificationChannel(this)
            StudyAlarmScheduler.scheduleDailyStudyAlarm(this)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        // Schedule the daily 12:00 PM study reminder alarm.
        StudyReminderReceiver.createNotificationChannel(this)
        StudyAlarmScheduler.scheduleDailyStudyAlarm(this)
        requestNotificationPermissionIfNeeded()

        // Start embedded HTTP server hosting backend + frontend
        embeddedServer = EmbeddedHttpServer(applicationContext, port = 8080).apply {
            start()
        }

        setContent {
            ParikshaTheme {
                ParikshaApp(embeddedPort = 8080)
            }
        }
    }

    private fun requestNotificationPermissionIfNeeded() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val granted = ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) {
                notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        embeddedServer?.stop()
    }
}

package com.pariksha.copilot.ui.theme

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

// ==========================================================
// GEN-Z STUDENT DESIGN SYSTEM — OBSIDIAN / VIOLET / CYAN / LIME
// ==========================================================

// Core Obsidian Surfaces
val Obsidian = Color(0xFF09090B)
val ObsidianElevated = Color(0xFF0F0F12)
val ObsidianCard = Color(0xFF141418)
val ObsidianBorder = Color(0xFF232329)
val ObsidianMuted = Color(0xFF2E2E36)

// Gen-Z Neon Accents
val ElectricViolet = Color(0xFF8B5CF6)
val ElectricVioletLight = Color(0xFFA78BFA)
val ElectricVioletDeep = Color(0xFF7C3AED)
val CyberCyan = Color(0xFF06B6D4)
val CyberCyanLight = Color(0xFF22D3EE)
val CyberCyanDeep = Color(0xFF0891B2)
val NeonLime = Color(0xFFA3E635)
val NeonLimeLight = Color(0xFFBEF264)
val NeonLimeDeep = Color(0xFF84CC16)
val HotPink = Color(0xFFF472B6)

// Text & neutral scale
val TextPrimary = Color(0xFFFAFAFA)
val TextSecondary = Color(0xFFA1A1AA)
val TextMuted = Color(0xFF71717A)
val TextFaint = Color(0xFF52525B)

// Backward-compatible aliases so every existing screen adopts the new theme
val Slate950 = Obsidian
val Slate900 = ObsidianCard
val Slate800 = ObsidianBorder
val Slate700 = Color(0xFF32323C)
val Slate600 = Color(0xFF3F3F46)
val Slate500 = Color(0xFF52525B)
val Slate400 = TextSecondary
val Slate300 = Color(0xFFD4D4D8)
val Slate200 = Color(0xFFE4E4E7)
val Slate100 = TextPrimary
val Slate50  = Color(0xFFFFFFFF)

val Amber500 = ElectricViolet
val Amber400 = ElectricVioletLight
val Amber600 = ElectricVioletDeep

val Blue600 = CyberCyan
val Blue500 = CyberCyan
val Blue400 = CyberCyanLight
val Blue900 = Color(0xFF083344)

val Emerald500 = NeonLime
val Emerald400 = NeonLimeLight
val Rose500 = Color(0xFFF43F5E)
val Rose400 = Color(0xFFFB7185)
val Purple500 = ElectricViolet
val Purple400 = ElectricVioletLight

// Legacy semantic aliases
val PrimaryBlue = ElectricViolet
val PrimaryBlueDark = ElectricVioletDeep
val AccentGold = NeonLime
val SurfaceDark = Obsidian
val CardDark = ObsidianCard
val Success = NeonLime
val Warning = CyberCyan
val Error = Rose500

private val GenZDarkColorScheme = darkColorScheme(
    primary = ElectricViolet,
    onPrimary = Color.White,
    primaryContainer = ElectricVioletDeep,
    onPrimaryContainer = Color.White,
    secondary = CyberCyan,
    onSecondary = Obsidian,
    secondaryContainer = CyberCyanDeep,
    onSecondaryContainer = Color.White,
    tertiary = NeonLime,
    onTertiary = Obsidian,
    tertiaryContainer = NeonLimeDeep,
    onTertiaryContainer = Obsidian,
    background = Obsidian,
    onBackground = TextPrimary,
    surface = ObsidianCard,
    onSurface = TextPrimary,
    surfaceVariant = ObsidianBorder,
    onSurfaceVariant = TextSecondary,
    outline = ObsidianBorder,
    error = Rose500,
    onError = Color.White
)

private val GenZLightColorScheme = lightColorScheme(
    primary = ElectricVioletDeep,
    onPrimary = Color.White,
    primaryContainer = ElectricVioletLight,
    onPrimaryContainer = Obsidian,
    secondary = CyberCyanDeep,
    onSecondary = Color.White,
    tertiary = NeonLimeDeep,
    onTertiary = Obsidian,
    background = Color(0xFFFAFAFC),
    onBackground = Obsidian,
    surface = Color.White,
    onSurface = Obsidian,
    surfaceVariant = Color(0xFFF1F1F5),
    onSurfaceVariant = Slate600,
    outline = Color(0xFFD4D4D8),
    error = Rose500,
    onError = Color.White
)

@Composable
fun ParikshaTheme(
    darkTheme: Boolean = true,
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) GenZDarkColorScheme else GenZLightColorScheme,
        typography = Typography(),
        content = content
    )
}

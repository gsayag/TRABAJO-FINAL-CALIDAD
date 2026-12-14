package com.example.myapplication

import android.content.Context
import android.content.ContextWrapper
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.platform.app.InstrumentationRegistry
import com.example.myapplication.data.TransactionRepository
import com.example.myapplication.model.TransactionType
import com.example.myapplication.ui.screens.AddTransactionScreen
import com.example.myapplication.ui.theme.MyApplicationTheme
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import java.math.BigDecimal
import java.util.UUID

/** Same assertions are run before and after fixes; preferences never use fuga_prefs. */
class QualityRegressionTest {
    @get:Rule(order = 0) val compose = createComposeRule()
    @get:Rule(order = 1) val timeout = org.junit.rules.Timeout.seconds(60)

    @Test fun DEF001_P02_formPreservesTwentyNineCents() {
        var saved: Number? = null
        compose.setContent { MyApplicationTheme {
            AddTransactionScreen { _, amount, _, _, _ -> saved = amount }
        } }
        compose.onAllNodes(hasSetTextAction())[0].performTextInput("0.29")
        compose.onAllNodes(hasSetTextAction())[1].performTextInput("Taxi prueba")
        compose.onNodeWithText("Guardar movimiento", substring = true).performScrollTo().performClick()
        compose.runOnIdle {
            val actual = saved ?: error("No se registr? el importe")
            // Baseline callback is Double units; corrected callback is Long cents.
            val cents = if (actual is Long) actual else BigDecimal(actual.toString()).movePointRight(2).longValueExact()
            assertEquals(29L, cents)
        }
    }

    @Test fun DEF003_P11_corruptionIsReportedAndOriginalPreserved() {
        val target = InstrumentationRegistry.getInstrumentation().targetContext
        val prefs = target.getSharedPreferences("quality-" + UUID.randomUUID(), Context.MODE_PRIVATE)
        val isolated = object : ContextWrapper(target) {
            override fun getSharedPreferences(name: String?, mode: Int) = prefs
        }
        val key = "fuga-mvp-transactions-v1"
        try {
            assertTrue(prefs.edit().putString(key, "[{broken").commit())
            val repo = TransactionRepository(isolated)
            var reported = false
            try { repo.listTransactions() } catch (_: IllegalStateException) { reported = true }
            assertTrue("Corruption must be explicit, never demo data", reported)
            assertEquals("[{broken", prefs.getString(key, null))
        } finally { prefs.edit().clear().commit() }
    }

    @Test fun DEF008_unknownTransactionTypeIsRejected() {
        var rejected = false
        try { TransactionType.fromValue("unknown") } catch (_: IllegalArgumentException) { rejected = true }
        assertTrue("Unknown types must not become expenses", rejected)
    }
}

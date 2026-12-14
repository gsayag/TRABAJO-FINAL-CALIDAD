package com.example.myapplication

import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.unit.dp
import com.example.myapplication.model.Transaction
import com.example.myapplication.model.TransactionType
import com.example.myapplication.ui.components.ScreenHeading
import com.example.myapplication.ui.components.TransactionListPanel
import com.example.myapplication.ui.screens.CategoriesScreen
import com.example.myapplication.ui.screens.DashboardScreen
import com.example.myapplication.ui.screens.HistoryScreen
import com.example.myapplication.ui.theme.MyApplicationTheme
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import java.time.YearMonth

/** Real composables, synthetic records, no IME input or native Toast dependency. */
class NewCodeCoverageTest {
    @get:Rule val compose = createComposeRule()
    private val period = YearMonth.of(2026, 12)
    private fun expense(id: String, cents: Long, description: String = "Taxi prueba") =
        Transaction(id, TransactionType.EXPENSE, cents, "Transporte", description, "2026-12-01")

    @Test fun headingPreservesLabelsWithDefaultAndCustomSpacing() {
        val custom = mutableStateOf(false)
        compose.setContent { MyApplicationTheme {
            if (custom.value) ScreenHeading("FINANZAS", "Mi actividad", "Periodo seleccionado", 16.dp)
            else ScreenHeading("FINANZAS", "Mi actividad", "Periodo seleccionado")
        } }
        compose.onNodeWithText("Mi actividad").assertIsDisplayed()
        compose.runOnIdle { custom.value = true }
        compose.onNodeWithText("FINANZAS").assertIsDisplayed()
        compose.onNodeWithText("Periodo seleccionado").assertIsDisplayed()
    }

    @Test fun readOnlyPanelTransitionsFromEmptyToExactFinancialRows() {
        val records = mutableStateOf(emptyList<Transaction>())
        compose.setContent { MyApplicationTheme {
            TransactionListPanel(records.value, "Sin movimientos de prueba")
        } }
        compose.onNodeWithText("Sin movimientos de prueba").assertIsDisplayed()
        compose.runOnIdle { records.value = listOf(expense("one", 29)) }
        compose.onNodeWithText("Taxi prueba").assertIsDisplayed()
        compose.onNodeWithText("− S/ 0.29").assertExists()
        compose.onNodeWithContentDescription("Eliminar Taxi prueba").assertDoesNotExist()
        compose.onNodeWithText("Sin movimientos de prueba").assertDoesNotExist()
    }

    @Test fun deletablePanelPassesTheChosenTransactionAndReturnsToEmptyState() {
        val transaction = expense("chosen", 58)
        val records = mutableStateOf(listOf(transaction))
        val deleted = mutableListOf<Transaction>()
        compose.setContent { MyApplicationTheme {
            TransactionListPanel(records.value, "Sin movimientos de prueba") { selected ->
                deleted.add(selected)
                records.value = records.value.filterNot { it.id == selected.id }
            }
        } }
        compose.onNodeWithContentDescription("Eliminar Taxi prueba").performClick()
        compose.onNodeWithText("Sin movimientos de prueba").assertIsDisplayed()
        compose.runOnIdle { assertEquals(listOf(transaction), deleted) }
    }

    @Test fun dashboardShowsExactBalanceAndInvokesHistoryNavigation() {
        val records = listOf(expense("expense", 29),
            expense("income", 100).copy(type = TransactionType.INCOME, category = "Ingresos"))
        var navigations = 0
        compose.setContent { MyApplicationTheme {
            DashboardScreen(records, period, onNavigateToHistory = { navigations++ }, onNavigateToAdd = {})
        } }
        compose.onNodeWithTag("balance").assertTextEquals("S/ 0.71")
        compose.onNodeWithText("Ver todos →").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(1, navigations) }
    }

    @Test fun categoriesShowFortySixtyDistributionForOnlyTheSelectedMonth() {
        val records = listOf(expense("forty", 4000),
            expense("sixty", 6000).copy(category = "Alimentación"),
            expense("previous", 9900).copy(date = "2026-11-30"))
        compose.setContent { MyApplicationTheme { CategoriesScreen(records, period) } }
        compose.onNodeWithText("S/ 100.00").assertExists()
        compose.onNodeWithText("S/ 60.00").assertExists()
        compose.onNodeWithText("S/ 40.00").assertExists()
        compose.onNodeWithText("Representa el 60%", substring = true).assertExists()
        compose.onNodeWithText("Distribución por categorías durante diciembre 2026.").assertExists()
    }

    @Test fun historyConfirmationDeletesOnlyChosenRecordAndUpdatesVisibleRows() {
        val records = mutableStateOf(listOf(expense("a", 29, "Taxi uno"), expense("b", 58, "Taxi dos")))
        val deleted = mutableListOf<String>()
        compose.setContent { MyApplicationTheme {
            HistoryScreen(records.value) { id ->
                deleted.add(id)
                records.value = records.value.filterNot { it.id == id }
            }
        } }
        compose.onNodeWithContentDescription("Eliminar Taxi uno").performScrollTo().performClick()
        compose.onNodeWithText("Cancelar").performClick()
        compose.runOnIdle { assertEquals(emptyList<String>(), deleted) }
        compose.onNodeWithContentDescription("Eliminar Taxi uno").performScrollTo().performClick()
        compose.onNodeWithText("Eliminar", useUnmergedTree = false).performClick()
        compose.onNodeWithText("Taxi uno").assertDoesNotExist()
        compose.onNodeWithText("Taxi dos").assertExists()
        compose.runOnIdle { assertEquals(listOf("a"), deleted) }
    }
}

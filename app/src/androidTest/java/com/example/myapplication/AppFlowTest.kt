package com.example.myapplication

import androidx.compose.runtime.Composable
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.platform.InterceptPlatformTextInput
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.junit4.StateRestorationTester
import com.example.myapplication.data.TransactionRepository
import com.example.myapplication.model.TransactionType
import com.example.myapplication.ui.screens.AddTransactionScreen
import com.example.myapplication.ui.theme.MyApplicationTheme
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import java.time.Clock
import java.time.Instant
import java.time.ZoneOffset
import kotlinx.coroutines.awaitCancellation

class AppFlowTest {
    @get:Rule(order = 0) val compose=createComposeRule()
    @get:Rule(order = 1) val timeout = org.junit.rules.Timeout.seconds(60)
    private val notifications = java.util.concurrent.CopyOnWriteArrayList<String>()
    private var focus: androidx.compose.ui.focus.FocusManager? = null
    private val clock=Clock.fixed(Instant.parse("2026-12-15T12:00:00Z"),ZoneOffset.UTC)

    @Composable
    @OptIn(ExperimentalComposeUiApi::class)
    private fun TestContent(content: @Composable () -> Unit) {
        // performTextInput exercises Compose semantics. Native IME window/session callbacks
        // must not outlive a restored/disposed test host and block Espresso synchronization.
        InterceptPlatformTextInput(interceptor = { _, _ -> awaitCancellation() }) {
            focus = LocalFocusManager.current
            MyApplicationTheme(content = content)
        }
    }

    private fun awaitText(text: String, substring: Boolean=false) {
        compose.waitUntil(15000) {
            compose.onAllNodesWithText(text,substring=substring).fetchSemanticsNodes().isNotEmpty() &&
                compose.onAllNodesWithTag("loading").fetchSemanticsNodes().isEmpty()
        }
    }
    private fun open(store: MemoryTransactionStorage): TransactionRepository {
        val repo=TransactionRepository(store)
        compose.setContent { TestContent { MainApp(repo,clock,onNotify = { notifications.add(it) }) } }
        awaitText("Tu control comienza aquí",true)
        return repo
    }
    private fun fill(amount: String, description: String) {
        compose.onNodeWithTag("amount").performTextInput(amount)
        compose.onNodeWithTag("description").performTextInput(description)
        // Finish input before restoration/navigation so the IME cannot outlive the test host.
        compose.runOnUiThread { focus?.clearFocus(force = true) }
    }
    @Test fun P02_validExpenseAppearsInHistoryPersistsAndUpdatesBalance() {
        val store=MemoryTransactionStorage()
        open(store)
        compose.onNodeWithContentDescription("Agregar movimiento").performClick()
        fill("0.29","Taxi prueba")
        compose.onNodeWithTag("save").performScrollTo().performClick()
        awaitText("Tu actividad")
        compose.onNodeWithText("Taxi prueba").assertExists()
        compose.onNodeWithText("− S/ 0.29").assertExists()
        assertEquals(29L,TransactionRepository(store).listTransactions().single().amount)
        assertEquals(listOf("Movimiento registrado correctamente"),notifications.toList())
        compose.onNodeWithText("Inicio").performClick()
        compose.onNodeWithTag("balance").assertTextEquals("S/ -0.29")
        compose.onNodeWithText("Categorías").performClick()
        compose.onAllNodesWithText("S/ 0.29").onFirst().assertExists()
    }
    @Test fun P03_invalidInputNeverCreatesTransactionAndShowsExplanation() {
        val store=MemoryTransactionStorage()
        open(store)
        compose.onNodeWithContentDescription("Agregar movimiento").performClick()
        fill("NaN","Taxi prueba")
        compose.onNodeWithTag("save").performScrollTo().performClick()
        compose.onNodeWithText("máximo dos decimales",substring=true).assertExists()
        assertTrue(TransactionRepository(store).listTransactions().isEmpty())
    }
    @Test fun DEF006_formSurvivesSavedStateRestoration() {
        val restoration=StateRestorationTester(compose)
        restoration.setContent { TestContent {
            AddTransactionScreen(clock=clock) { _,_,_,_,_ -> }
        } }
        fill("19.99","Borrador prueba")
        restoration.emulateSavedInstanceStateRestore()
        compose.onNodeWithTag("amount").assertTextContains("19.99")
        compose.onNodeWithTag("description").assertTextContains("Borrador prueba")
        compose.onNodeWithTag("date").assertTextContains("2026-12-15")
    }
    @Test fun DEF006_navigationAndDraftSurviveWholeAppRestoration() {
        val restoration=StateRestorationTester(compose)
        val repo=TransactionRepository(MemoryTransactionStorage())
        restoration.setContent { TestContent { MainApp(repo,clock,onNotify = { notifications.add(it) }) } }
        awaitText("Tu control comienza aquí",true)
        compose.onNodeWithContentDescription("Agregar movimiento").performClick()
        fill("0.58","Borrador integrado")
        restoration.emulateSavedInstanceStateRestore()
        awaitText("Nuevo movimiento")
        compose.onNodeWithTag("amount").assertTextContains("0.58")
        compose.onNodeWithTag("description").assertTextContains("Borrador integrado")
    }
    @Test fun P06_selectedPeriodChangesBothDashboardAndCategoriesAndHistoryRetainsAll() {
        val store=MemoryTransactionStorage()
        val repo=TransactionRepository(store)
        repo.addTransaction(TransactionType.EXPENSE,1000,"Transporte","Noviembre prueba","2026-11-30")
        repo.addTransaction(TransactionType.EXPENSE,2500,"Transporte","Diciembre prueba","2026-12-01")
        open(store)
        compose.onNodeWithText("S/ 25.00").assertExists()
        compose.onNodeWithText("Mes anterior").performClick()
        compose.onNodeWithText("NOVIEMBRE 2026").assertExists()
        compose.onNodeWithText("S/ 10.00").assertExists()
        compose.onNodeWithText("Categorías").performClick()
        compose.onNodeWithText("Distribución por categorías durante noviembre 2026.").assertExists()
        compose.onNodeWithText("Mes siguiente").performClick()
        compose.onNodeWithText("Distribución por categorías durante diciembre 2026.").assertExists()
        compose.onNodeWithText("Actividad").performClick()
        compose.onNodeWithText("Noviembre prueba").assertExists()
        compose.onNodeWithText("Diciembre prueba").assertExists()
    }
    @Test fun P09_cancelDeletionPreservesAndConfirmRemovesOnlySelectedId() {
        val store=MemoryTransactionStorage()
        val repo=TransactionRepository(store)
        repo.addTransaction(TransactionType.EXPENSE,29,"Transporte","Taxi uno","2026-12-01")
        val other=repo.addTransaction(TransactionType.EXPENSE,29,"Transporte","Taxi dos","2026-12-01")
        open(store)
        compose.onNodeWithText("Actividad").performClick()
        compose.onNodeWithContentDescription("Eliminar Taxi uno").performClick()
        compose.onNodeWithText("Cancelar").performClick()
        assertEquals(2,repo.listTransactions().size)
        assertTrue(notifications.isEmpty())
        compose.onNodeWithContentDescription("Eliminar Taxi uno").performClick()
        compose.onNodeWithText("Eliminar",useUnmergedTree=false).performClick()
        compose.waitUntil(15000) { repo.listTransactions().size==1 }
        awaitText("Taxi dos")
        assertEquals(listOf(other.id),TransactionRepository(store).listTransactions().map { it.id })
        assertEquals(listOf("Movimiento eliminado"),notifications.toList())
    }
    @Test fun P11_corruptedStorageDisplaysErrorInsteadOfDemoFinancialData() {
        val store=MemoryTransactionStorage("[{broken")
        val repo=TransactionRepository(store)
        compose.setContent { TestContent { MainApp(repo,clock,onNotify = { notifications.add(it) }) } }
        awaitText("Los datos originales se conservaron",true)
        compose.onNodeWithText("Sueldo mensual").assertDoesNotExist()
        assertEquals("[{broken",store.raw)
    }
}

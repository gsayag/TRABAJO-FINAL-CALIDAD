package com.example.myapplication

import com.example.myapplication.data.TransactionRepository
import com.example.myapplication.data.TransactionStorage
import com.example.myapplication.domain.*
import com.example.myapplication.model.*
import org.junit.Assert.*
import org.junit.Test
import java.time.YearMonth
import java.util.concurrent.Callable
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class FinancialEdgeCasesTest {
    private val december = YearMonth.of(2026, 12)
    private fun expense(id: String, cents: Long, category: String = "Transporte",
                        date: String = "2026-12-01") =
        Transaction(id, TransactionType.EXPENSE, cents, category, "Compra prueba", date)

    @Test fun P07_categoryBreakdownReportsFortySixtyAndMatchesExpenseTotal() {
        // Arrange: exact cents, two categories, an income and a previous-period expense.
        val entries = listOf(expense("a", 4000), expense("b", 6000, "Alimentación"),
            expense("old", 9900, date = "2026-11-30"),
            expense("income", 50000).copy(type = TransactionType.INCOME, category = "Ingresos"))
        // Act
        val stats = Finance.categoryBreakdown(entries, december)
        // Assert: ordering, amounts and denominator exclude income and other periods.
        assertEquals(listOf(ExpenseCategory.ALIMENTACION, ExpenseCategory.TRANSPORTE), stats.map { it.category })
        assertEquals(listOf(6000L, 4000L), stats.map { it.value })
        assertEquals(10000L, stats.sumOf { it.value })
        assertEquals(Finance.totals(Finance.inPeriod(entries, december)).expenses, stats.sumOf { it.value })
    }

    @Test fun P07_categoryBreakdownCombinesCaseInsensitiveCategoriesAndDropsEmptyOnes() {
        val entries = listOf(expense("a", 29, "transporte"), expense("b", 58, "Transporte"))
        val stats = Finance.categoryBreakdown(entries, december)
        assertEquals(listOf(CategoryStat(ExpenseCategory.TRANSPORTE, 87)), stats)
        assertTrue(Finance.categoryBreakdown(entries, december.plusMonths(1)).isEmpty())
        assertTrue(Finance.categoryBreakdown(emptyList(), december).isEmpty())
    }

    @Test fun P08_historySearchMatchesCategoryAndOrdersByDateThenIdWithoutMutatingInput() {
        val entries = listOf(expense("a", 29), expense("b", 58),
            expense("old", 1, date = "2026-11-30"), expense("other", 1, "Salud"))
        val actual = Finance.history(entries, "TRANSPORTE", "expense")
        assertEquals(listOf("b", "a", "old"), actual.map { it.id })
        assertEquals(listOf("a", "b", "old", "other"), entries.map { it.id })
        assertTrue(Finance.history(entries, "TRANSPORTE", "income").isEmpty())
    }

    @Test fun RF02_balanceRejectsOverflowAndFormatsTheSmallestLongWithoutNegatingIt() {
        assertThrows(ArithmeticException::class.java) { FinancialTotals(Long.MIN_VALUE, 1).balance }
        assertEquals("S/ -92233720368547758.08", Money.format(Long.MIN_VALUE))
        assertEquals(-87L, FinancialTotals(0, 87).balance)
    }

    @Test fun RF03_invalidCalendarDatesAndDescriptionBoundariesAreValidated() {
        for (date in listOf("2026-13-01", "2026-04-31", "2026-00-01", "2027-02-29", "2026-12-00")) {
            assertNotNull(date, TransactionValidation.error("Compra prueba", date))
        }
        assertNull(TransactionValidation.error("a".repeat(90), "2028-02-29"))
        assertNotNull(TransactionValidation.error(" ".repeat(90), "2028-02-29"))
    }

    @Test fun RF06_twoRepositoriesDoNotLoseConsecutiveConcurrentWrites() {
        val storage = object : TransactionStorage {
            private var raw: String? = null
            override fun read() = raw
            override fun write(json: String) { raw = json }
        }
        val repositories = listOf(TransactionRepository(storage), TransactionRepository(storage))
        val executor = Executors.newFixedThreadPool(2)
        try {
            val writes = (1..40).map { index -> Callable {
                repositories[index % 2].addTransaction(TransactionType.EXPENSE, 29,
                    "Transporte", "Compra prueba $index", "2026-12-01")
            } }
            val submitted = executor.invokeAll(writes, 30, TimeUnit.SECONDS).map { it.get() }
            val reopened = TransactionRepository(storage).listTransactions()
            assertEquals(40, reopened.size)
            assertEquals(submitted.map { it.id }.toSet(), reopened.map { it.id }.toSet())
            assertEquals(40, reopened.map { it.id }.distinct().size)
            assertEquals(1160L, Finance.totals(reopened).expenses)
        } finally { executor.shutdownNow() }
    }
}

package com.example.myapplication

import com.example.myapplication.domain.Finance
import com.example.myapplication.model.ExpenseCategory
import com.example.myapplication.model.Transaction
import com.example.myapplication.model.TransactionType
import org.junit.Assert.*
import org.junit.Test
import java.time.YearMonth

class CategoryRegressionTest {
    private fun expense(id: String, cents: Long, date: String) =
        Transaction(id, TransactionType.EXPENSE, cents, "Transporte", "Viaje prueba", date)

    @Test fun leapFebruaryCategoryTotalsExcludeMarchAndIncomeWithoutLosingCents() {
        val transactions = listOf(expense("first", 29, "2028-02-01"),
            expense("last", 58, "2028-02-29"), expense("march", 999, "2028-03-01"),
            expense("income", 10000, "2028-02-29").copy(type = TransactionType.INCOME, category = "Ingresos"))
        val breakdown = Finance.categoryBreakdown(transactions, YearMonth.of(2028, 2))
        assertEquals(1, breakdown.size)
        assertEquals(ExpenseCategory.TRANSPORTE, breakdown.single().category)
        assertEquals(87L, breakdown.single().value)
        assertEquals(4, transactions.size)
    }

    @Test fun categoryOverflowIsRejectedAndIncomeOnlyPeriodHasNoExpenseCategories() {
        val entries = listOf(expense("max", Long.MAX_VALUE, "2026-12-01"),
            expense("overflow", 1, "2026-12-01"))
        assertThrows(ArithmeticException::class.java) {
            Finance.categoryBreakdown(entries, YearMonth.of(2026, 12))
        }
        val onlyIncome = listOf(expense("income", 100, "2026-12-01")
            .copy(type = TransactionType.INCOME, category = "Ingresos"))
        assertTrue(Finance.categoryBreakdown(onlyIncome, YearMonth.of(2026, 12)).isEmpty())
    }
}

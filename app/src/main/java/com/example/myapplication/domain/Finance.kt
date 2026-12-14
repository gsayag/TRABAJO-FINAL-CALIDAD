package com.example.myapplication.domain

import com.example.myapplication.model.Transaction
import com.example.myapplication.model.TransactionType
import com.example.myapplication.model.ExpenseCategory
import java.time.Clock
import java.time.LocalDate
import java.time.YearMonth
import java.time.format.DateTimeFormatter
import java.time.format.DateTimeParseException
import java.util.Locale

object Dates {
    fun today(clock: Clock = Clock.systemDefaultZone()): LocalDate = LocalDate.now(clock)
    fun period(clock: Clock = Clock.systemDefaultZone()): YearMonth = YearMonth.now(clock)
    fun parse(value: String): LocalDate {
        require(Regex("""[0-9]{4}-[0-9]{2}-[0-9]{2}""").matches(value)) { "Fecha inválida: usa AAAA-MM-DD." }
        return LocalDate.parse(value)
    }
    fun label(period: YearMonth): String = period.format(DateTimeFormatter.ofPattern("MMMM yyyy", Locale.forLanguageTag("es-PE")))
}

object TransactionValidation {
    fun error(description: String, date: String): String? {
        if (description.trim().length !in 3..90) return "La descripción debe tener entre 3 y 90 caracteres."
        return try { Dates.parse(date); null } catch (_: DateTimeParseException) {
            "Fecha inválida: usa AAAA-MM-DD."
        } catch (_: IllegalArgumentException) { "Fecha inválida: usa AAAA-MM-DD." }
    }
}

data class FinancialTotals(val income: Long, val expenses: Long) {
    val balance: Long get() = Math.subtractExact(income, expenses)
}

data class CategoryStat(val category: ExpenseCategory, val value: Long)

object Finance {
    /** Existing category-screen calculation, independently testable without Compose. */
    fun categoryBreakdown(transactions: List<Transaction>, period: YearMonth): List<CategoryStat> {
        val expenses = inPeriod(transactions, period).filter { it.type == TransactionType.EXPENSE }
        return ExpenseCategory.entries.map { category ->
            CategoryStat(category, sum(expenses.filter {
                it.category.equals(category.displayName, ignoreCase = true)
            }))
        }.filter { it.value > 0 }.sortedByDescending { it.value }
    }

    fun inPeriod(transactions: List<Transaction>, period: YearMonth): List<Transaction> =
        transactions.filter { YearMonth.from(Dates.parse(it.date)) == period }

    fun sum(transactions: List<Transaction>): Long = transactions.fold(0L) { total, tx -> Math.addExact(total, tx.amount) }

    fun totals(transactions: List<Transaction>): FinancialTotals = FinancialTotals(
        sum(transactions.filter { it.type == TransactionType.INCOME }),
        sum(transactions.filter { it.type == TransactionType.EXPENSE })
    )

    fun history(transactions: List<Transaction>, search: String, filter: String): List<Transaction> =
        transactions.filter {
            (filter == "all" || it.type.value == filter) &&
                (search.isBlank() || it.description.contains(search, true) || it.category.contains(search, true))
        }.sortedWith(compareByDescending<Transaction> { it.date }.thenByDescending { it.id })
}

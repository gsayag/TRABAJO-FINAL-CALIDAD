package com.example.myapplication

import com.example.myapplication.domain.*
import com.example.myapplication.model.*
import org.junit.Assert.*
import org.junit.Test
import java.time.*

class FinanceTest {
    private fun tx(id: String, cents: Long, type: TransactionType = TransactionType.EXPENSE,
                   date: String = "2026-12-01") = Transaction(id, type, cents,
        if (type == TransactionType.INCOME) "Ingresos" else "Transporte", "Taxi prueba", date)

    @Test fun P01_requiredAmountsPreserveCents() {
        val cases = mapOf("0.01" to 1L, "0.29" to 29L, "0.58" to 58L, "1.01" to 101L,
            "19.99" to 1999L, "100.00" to 10000L, "9999.99" to 999999L)
        cases.forEach { (input, expected) -> assertEquals(input, expected, Money.parse(input)) }
    }
    @Test fun P01_everyCentUpToOneHundredSolesRoundTrips() {
        for (cents in 1L..10000L) assertEquals(cents, Money.parse(Money.decimal(cents)))
    }
    @Test fun P03_invalidAndExcessiveAmountsAreRejected() {
        listOf("", " ", "-1", "0", "abc", "NaN", "Infinity", "1e2", "1,2.3",
            "100000000.01", "9999999999999999999999999999").forEach {
            assertThrows(it, IllegalArgumentException::class.java) { Money.parse(it) }
        }
    }
    @Test fun P03_existingUpperBoundaryRemainsValid() {
        assertEquals(10000000000L, Money.parse("100000000"))
    }
    @Test fun P04_extraDecimalsAreRejectedRatherThanTruncated() {
        listOf("0.001", "2.345", "2.340").forEach {
            assertThrows(IllegalArgumentException::class.java) { Money.parse(it) }
        }
        assertEquals(234L, Money.parse("2.34"))
    }
    @Test fun P01_commaAndPointAreEquivalent() {
        assertEquals(29L, Money.parse("0,29"))
        assertEquals(29L, Money.parse(" 0.29 "))
    }
    @Test fun moneyFormattingHandlesSignedBalancesExactly() {
        assertEquals("S/ -0.29", Money.format(-29L))
        assertEquals("S/ 0.00", Money.format(0))
    }
    @Test fun P05_descriptionAndDateValidation() {
        assertNotNull(TransactionValidation.error("ab", "2026-12-01"))
        assertNull(TransactionValidation.error(" abc ", "2026-12-01"))
        assertNotNull(TransactionValidation.error("abc", "2026-02-29"))
        assertNull(TransactionValidation.error("abc", "2028-02-29"))
        assertNotNull(TransactionValidation.error("abc", "2026-2-01"))
        assertNotNull(TransactionValidation.error("x".repeat(91), "2026-12-01"))
    }
    @Test fun P06_clockControlsTodayAndCurrentMonth() {
        val clock = Clock.fixed(Instant.parse("2027-01-01T02:00:00Z"), ZoneId.of("America/Lima"))
        assertEquals(LocalDate.of(2026,12,31), Dates.today(clock))
        assertEquals(YearMonth.of(2026,12), Dates.period(clock))
        assertEquals(YearMonth.of(2027,1), Dates.period(clock).plusMonths(1))
    }
    @Test fun P06_periodsIncludeJanuaryDecemberAndLeapFebruary() {
        val list = listOf(tx("nov",100,date="2026-11-30"), tx("dec",2500),
            tx("jan",300,date="2027-01-01"), tx("feb",400,date="2028-02-29"))
        for ((period,id) in listOf("2026-11" to "nov", "2026-12" to "dec",
                "2027-01" to "jan", "2028-02" to "feb")) {
            assertEquals(listOf(id), Finance.inPeriod(list,YearMonth.parse(period)).map { it.id })
        }
        assertTrue(Finance.inPeriod(list,YearMonth.of(2026,2)).isEmpty())
        assertEquals(4,list.size)
    }
    @Test fun P07_emptyAndSingleTransactions() {
        assertEquals(0L,Finance.totals(emptyList()).balance)
        assertEquals(-29L,Finance.totals(listOf(tx("one",29))).balance)
        assertEquals(29L,Finance.totals(listOf(tx("one",29,TransactionType.INCOME))).balance)
    }
    @Test fun P07_incomeAndExpenseTotalsAndNegativeBalance() {
        val list=listOf(tx("i",10000,TransactionType.INCOME),tx("e1",2000),tx("e2",3000),
            tx("previous",1000,date="2026-11-30"))
        assertEquals(4000L,Finance.totals(list).balance)
        val monthly=Finance.totals(Finance.inPeriod(list,YearMonth.of(2026,12)))
        assertEquals(10000L,monthly.income)
        assertEquals(5000L,monthly.expenses)
        assertEquals(5000L,monthly.balance)
        assertEquals(-5000L,Finance.totals(list.filter { it.type==TransactionType.EXPENSE }).balance+1000L)
    }
    @Test fun P07_onlyIncomeAndOnlyExpenseListsHaveCorrectTotals() {
        val income=Finance.totals(listOf(tx("a",29,TransactionType.INCOME),tx("b",58,TransactionType.INCOME)))
        assertEquals(87L,income.income)
        assertEquals(0L,income.expenses)
        assertEquals(87L,income.balance)
        val expense=Finance.totals(listOf(tx("a",29),tx("b",58)))
        assertEquals(0L,expense.income)
        assertEquals(87L,expense.expenses)
        assertEquals(-87L,expense.balance)
    }
    @Test fun P06_previousMonthAndYearBoundaryUseControlledTime() {
        val january=Clock.fixed(Instant.parse("2027-01-15T12:00:00Z"),ZoneOffset.UTC)
        assertEquals(YearMonth.of(2026,12),Dates.period(january).minusMonths(1))
        assertEquals(LocalDate.of(2028,2,29),Dates.parse("2028-02-29"))
    }
    @Test fun P07_decimalSumsAreExact() {
        val list=listOf(tx("a",29),tx("b",58),tx("c",1999))
        assertEquals(2086L,Finance.totals(list).expenses)
    }
    @Test fun P08_historySearchTypeAndClearFilters() {
        val list=listOf(tx("1",100),tx("2",200,TransactionType.INCOME),
            tx("3",300).copy(description="Comida",category="Alimentación"))
        assertEquals(listOf("1"),Finance.history(list,"TAXI","expense").map { it.id })
        assertEquals(3,Finance.history(list,"","all").size)
    }
    @Test fun sumsRejectOverflowInsteadOfWrapping() {
        assertThrows(ArithmeticException::class.java) {
            Finance.totals(listOf(tx("a",Long.MAX_VALUE),tx("b",1)))
        }
    }
    @Test fun DEF008_unknownTypeIsRejected() {
        assertThrows(IllegalArgumentException::class.java) { TransactionType.fromValue("unknown") }
        assertEquals(TransactionType.INCOME,TransactionType.fromValue("INCOME"))
    }
}

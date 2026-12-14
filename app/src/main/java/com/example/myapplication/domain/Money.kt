package com.example.myapplication.domain

import java.math.BigDecimal

/** PEN minor units. Existing upper bound retained; extra decimals are rejected, never truncated. */
object Money {
    const val MAX_CENTS = 10_000_000_000L
    private val input = Regex("""[0-9]+([.,][0-9]{1,2})?""")

    fun parse(text: String): Long {
        val value = text.trim()
        require(value.length <= 32 && input.matches(value)) {
            "Ingresa un importe con máximo dos decimales, usando punto o coma."
        }
        val decimal = BigDecimal(value.replace(',', '.'))
        require(decimal.signum() > 0 && decimal <= BigDecimal("100000000")) {
            "El importe debe ser mayor que cero y no superar S/ 100000000.00."
        }
        return decimal.movePointRight(2).longValueExact()
    }

    /** Legacy JSON numbers may use scientific notation; conversion stays decimal and exact. */
    fun legacy(number: String): Long {
        val decimal = BigDecimal(number)
        val cents = decimal.movePointRight(2).longValueExact()
        require(cents in 1..MAX_CENTS) { "Importe almacenado inválido" }
        return cents
    }

    fun decimal(cents: Long): String = BigDecimal.valueOf(cents, 2).toPlainString()
    fun format(cents: Long): String = "S/ ${decimal(cents)}"
}

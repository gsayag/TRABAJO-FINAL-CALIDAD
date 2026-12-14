package com.example.myapplication.data

import android.content.Context
import com.example.myapplication.domain.Dates
import com.example.myapplication.domain.Money
import com.example.myapplication.domain.TransactionValidation
import com.example.myapplication.model.ExpenseCategory
import com.example.myapplication.model.Transaction
import com.example.myapplication.model.TransactionType
import org.json.JSONArray
import org.json.JSONException
import org.json.JSONObject
import java.time.format.DateTimeParseException
import java.util.UUID

class TransactionRepository(private val storage: TransactionStorage) {
    constructor(context: Context) : this(PreferencesTransactionStorage(
        context.getSharedPreferences("fuga_prefs", Context.MODE_PRIVATE)))

    // Shared lock protects read-modify-write across repositories in this application process.
    private companion object { val lock = Any() }

    val demoTransactions: List<Transaction> get() {
        val today = Dates.today()
        return listOf(
            Transaction("demo-1", TransactionType.INCOME, 380000, "Ingresos", "Sueldo mensual", today.toString()),
            Transaction("demo-2", TransactionType.EXPENSE, 1850, "Transporte", "Taxi al trabajo", today.toString()),
            Transaction("demo-3", TransactionType.EXPENSE, 3990, "Entretenimiento", "Streaming mensual", today.toString()),
            Transaction("demo-4", TransactionType.EXPENSE, 18640, "Alimentación", "Compras del mercado", today.toString()),
            Transaction("demo-5", TransactionType.EXPENSE, 8990, "Servicios", "Internet hogar", today.toString()),
            Transaction("demo-6", TransactionType.EXPENSE, 3850, "Alimentación", "Almuerzo", today.toString()),
            Transaction("demo-7", TransactionType.EXPENSE, 4720, "Servicios", "Recibo de agua", today.toString()),
            Transaction("demo-8", TransactionType.INCOME, 90000, "Ingresos", "Trabajo freelance", today.toString()),
            Transaction("demo-9", TransactionType.EXPENSE, 14500, "Compras", "Accesorios personales", today.toString()),
            Transaction("demo-10", TransactionType.EXPENSE, 7400, "Transporte", "Combustible", today.minusMonths(1).toString())
        )
    }

    fun listTransactions(): List<Transaction> = synchronized(lock) {
        val raw = storage.read() ?: return@synchronized emptyList()
        try {
            val array = JSONArray(raw)
            val records = (0 until array.length()).map { index ->
                val obj = array.getJSONObject(index)
                fun text(key: String): String = obj.get(key) as? String
                    ?: throw IllegalArgumentException("Campo inválido")
                val legacy = obj.get("amount")
                require(legacy is Number)
                val cents = Money.legacy(legacy.toString())
                if (obj.has("amountCents")) {
                    val exact = obj.get("amountCents")
                    require(exact is Number && java.math.BigDecimal(exact.toString()).longValueExact() == cents)
                }
                Transaction(text("id"), TransactionType.fromValue(text("type")), cents,
                    text("category"), text("description"), text("date")).also { validate(it) }
            }
            require(records.map { it.id }.distinct().size == records.size)
            records
        } catch (_: JSONException) { throw damaged() }
          catch (_: IllegalArgumentException) { throw damaged() }
          catch (_: ArithmeticException) { throw damaged() }
          catch (_: DateTimeParseException) { throw damaged() }
    }

    fun addTransaction(type: TransactionType, amount: Long, category: String,
                       description: String, date: String): Transaction = synchronized(lock) {
        val current = listTransactions()
        val tx = Transaction("m-${System.currentTimeMillis()}-${UUID.randomUUID()}", type, amount, category, description.trim(), date)
        validate(tx)
        saveTransactions(current + tx)
        tx
    }

    fun deleteTransaction(id: String) = synchronized(lock) {
        saveTransactions(listTransactions().filter { it.id != id })
    }

    fun resetToDemo() = synchronized(lock) {
        listTransactions() // Never overwrite corrupt data, even through the explicit demo helper.
        saveTransactions(demoTransactions)
    }

    private fun validate(tx: Transaction) {
        require(tx.id.isNotBlank() && tx.amount in 1..Money.MAX_CENTS)
        require(TransactionValidation.error(tx.description, tx.date) == null)
        require(if (tx.type == TransactionType.INCOME) tx.category == "Ingresos"
            else ExpenseCategory.entries.any { it.displayName == tx.category })
    }

    private fun damaged() = RepositoryException(
        "No se pudieron leer los movimientos. Los datos originales se conservaron; no se permite guardar ni eliminar hasta recuperarlos.")

    private fun saveTransactions(transactions: List<Transaction>) {
        val array = JSONArray()
        transactions.forEach { tx ->
            array.put(JSONObject().put("id", tx.id).put("type", tx.type.value)
                .put("amount", java.math.BigDecimal(Money.decimal(tx.amount)))
                .put("amountCents", tx.amount).put("category", tx.category)
                .put("description", tx.description).put("date", tx.date))
        }
        storage.write(array.toString())
    }
}

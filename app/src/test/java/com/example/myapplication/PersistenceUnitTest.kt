package com.example.myapplication

import android.content.SharedPreferences
import com.example.myapplication.data.*
import com.example.myapplication.domain.*
import com.example.myapplication.model.*
import org.junit.Assert.*
import org.junit.Test
import java.time.YearMonth

/** Fixtures are synthetic. Android integration tests remain authoritative for platform JSON behavior. */
class PersistenceUnitTest {
    private class Store(var raw: String? = null) : TransactionStorage {
        var writes=0
        var fail=false
        override fun read()=raw
        override fun write(json: String) {
            if(fail) throw RepositoryException("Fallo de disco simulado")
            raw=json;writes++
        }
    }
    private val legacy="""[{"id":"original","type":"expense","amount":0.29,"category":"Transporte","description":"Taxi prueba","date":"2026-12-01"}]"""
    private fun expense(repo: TransactionRepository,cents: Long=29,date: String="2026-12-01") =
        repo.addTransaction(TransactionType.EXPENSE,cents,"Transporte","Taxi prueba",date)

    @Test fun RF06_missingAndEmptyStoreNeverInjectDemoOrWrite() {
        for(raw in listOf(null,"[]")) {
            val store=Store(raw)
            assertTrue(TransactionRepository(store).listTransactions().isEmpty())
            assertEquals(raw,store.raw)
            assertEquals(0,store.writes)
        }
    }
    @Test fun RF01_legacyAmountsAreReadExactlyAndPersistedWithMatchingCents() {
        val store=Store(legacy)
        val repository=TransactionRepository(store)
        assertEquals(29L,repository.listTransactions().single().amount)
        assertEquals(0,store.writes)
        expense(repository,58)
        val reopened=TransactionRepository(store).listTransactions()
        assertEquals(listOf(29L,58L),reopened.map { it.amount })
        assertEquals(2,reopened.map { it.id }.distinct().size)
        assertTrue(store.raw!!.contains("amountCents"))
    }
    @Test fun RF06_corruptMixedAndWrongTypedRecordsPreserveOriginalAndBlockMutations() {
        val fixtures=listOf("", "null", "{}", "[{broken", "[{}]",
            legacy.dropLast(1)+",{}]",
            legacy.replace("\"original\"","7"),legacy.replace("original",""),
            legacy.replace("expense","unknown"),legacy.replace("0.29","\"0.29\""),
            legacy.replace("0.29","null"),legacy.replace("0.29","0"),
            legacy.replace("0.29","100000000.01"),legacy.replace("0.29","0.001"),
            legacy.replace("2026-12-01","2026-02-29"),legacy.replace("Transporte","Sin categoria"))
        for(raw in fixtures) {
            val store=Store(raw);val repo=TransactionRepository(store)
            assertThrows(raw,RepositoryException::class.java) { repo.listTransactions() }
            assertThrows(RepositoryException::class.java) { expense(repo) }
            assertThrows(RepositoryException::class.java) { repo.deleteTransaction("original") }
            assertThrows(RepositoryException::class.java) { repo.resetToDemo() }
            assertEquals(raw,store.raw)
            assertEquals(0,store.writes)
        }
    }
    @Test fun RF06_duplicateIdsAndConflictingMinorUnitsAreRejected() {
        for(raw in listOf(legacy.dropLast(1)+","+legacy.drop(1),
            legacy.replace("0.29","0.29,\"amountCents\":28"),
            legacy.replace("0.29","0.29,\"amountCents\":\"29\""))) {
            val store=Store(raw)
            assertThrows(RepositoryException::class.java) { TransactionRepository(store).listTransactions() }
            assertEquals(raw,store.raw)
        }
    }
    @Test fun RF02_invalidRepositoryInputsDoNotOverwriteExistingRecords() {
        val store=Store(legacy);val repo=TransactionRepository(store)
        for(cents in listOf(-1L,0L,Money.MAX_CENTS+1)) {
            assertThrows(IllegalArgumentException::class.java) { expense(repo,cents) }
        }
        assertThrows(IllegalArgumentException::class.java) {
            repo.addTransaction(TransactionType.INCOME,100,"Transporte","abc","2026-12-01")
        }
        assertThrows(IllegalArgumentException::class.java) {
            repo.addTransaction(TransactionType.EXPENSE,100,"Transporte","ab","2026-12-01")
        }
        assertEquals(legacy,store.raw);assertEquals(0,store.writes)
    }
    @Test fun RF03_roundTripRecreationDeletionAndPeriodTotalsRemainConsistent() {
        val store=Store();val repo=TransactionRepository(store)
        expense(repo,1000,"2026-11-30")
        repo.addTransaction(TransactionType.INCOME,10000,"Ingresos","Ingreso prueba","2026-12-01")
        val chosen=expense(repo,2000);expense(repo,3000)
        val before=TransactionRepository(store).listTransactions()
        assertEquals(4000L,Finance.totals(before).balance)
        assertEquals(5000L,Finance.totals(Finance.inPeriod(before,YearMonth.of(2026,12))).expenses)
        repo.deleteTransaction(chosen.id)
        val after=TransactionRepository(store).listTransactions()
        assertFalse(after.any { it.id==chosen.id })
        assertEquals(6000L,Finance.totals(after).balance)
        assertEquals(3,after.size)
    }
    @Test fun RF06_writeFailurePropagatesWithoutReturningSuccess() {
        val store=Store(legacy).also { it.fail=true }
        assertThrows(RepositoryException::class.java) { expense(TransactionRepository(store)) }
        assertEquals(legacy,store.raw)
    }
    @Test fun RF06_explicitDemoResetIsReadableButNeverAutomatic() {
        val store=Store();val repo=TransactionRepository(store)
        assertTrue(repo.listTransactions().isEmpty())
        repo.resetToDemo()
        val demo=TransactionRepository(store).listTransactions()
        assertEquals(10,demo.size)
        assertEquals(10,demo.map { it.id }.distinct().size)
        assertTrue(demo.all { it.amount>0 && TransactionValidation.error(it.description,it.date)==null })
    }
    @Test fun RF04_typeAndCategoryNormalizationPreserveClassification() {
        assertEquals(TransactionType.INCOME,TransactionType.fromValue("INCOME"))
        assertEquals(ExpenseCategory.TRANSPORTE,ExpenseCategory.fromString("transporte"))
        assertEquals(ExpenseCategory.OTROS,ExpenseCategory.fromString("no definida"))
        val expense=Transaction("id",TransactionType.EXPENSE,29,"Transporte","Taxi prueba","2026-12-01")
        val income=expense.copy(type=TransactionType.INCOME,category="Ingresos")
        assertEquals(ExpenseCategory.TRANSPORTE.symbol,expense.symbol)
        assertNotEquals(expense.symbol,income.symbol)
    }
    @Test fun RF02_legacyMoneyRejectsInvalidScaleAndRange() {
        for(value in listOf("-0.01","0","100000000.01","0.001","9223372036854775808")) {
            assertThrows(RuntimeException::class.java) { Money.legacy(value) }
        }
        assertEquals(10000L,Money.legacy("1E+2"))
        assertTrue(Dates.label(YearMonth.of(2026,12)).contains("2026"))
    }

    /** Implements only SharedPreferences behavior used by the adapter; no Android static calls. */
    private class Preferences(initial: String?=null, val outcomes: MutableList<Boolean> = mutableListOf()) : SharedPreferences {
        val values=mutableMapOf<String,Any?>().also { if(initial!=null) it[PreferencesTransactionStorage.KEY]=initial }
        override fun getAll(): MutableMap<String,*> = values.toMutableMap()
        override fun getString(key: String?,defValue: String?): String? {
            val v=values[key] ?: return defValue
            return v as String
        }
        override fun contains(key: String?)=values.containsKey(key)
        override fun getStringSet(key: String?,defValues: MutableSet<String>?): MutableSet<String>? = throw UnsupportedOperationException()
        override fun getInt(key: String?,defValue: Int)=throw UnsupportedOperationException()
        override fun getLong(key: String?,defValue: Long)=throw UnsupportedOperationException()
        override fun getFloat(key: String?,defValue: Float)=throw UnsupportedOperationException()
        override fun getBoolean(key: String?,defValue: Boolean)=throw UnsupportedOperationException()
        override fun registerOnSharedPreferenceChangeListener(listener: SharedPreferences.OnSharedPreferenceChangeListener?) {}
        override fun unregisterOnSharedPreferenceChangeListener(listener: SharedPreferences.OnSharedPreferenceChangeListener?) {}
        override fun edit(): SharedPreferences.Editor = object : SharedPreferences.Editor {
            val pending=mutableMapOf<String,Any?>();var clearAll=false
            override fun putString(key: String?,value: String?): SharedPreferences.Editor {pending[key!!]=value;return this}
            override fun remove(key: String?): SharedPreferences.Editor {pending[key!!]=null;return this}
            override fun clear(): SharedPreferences.Editor {clearAll=true;return this}
            override fun commit(): Boolean {
                if(clearAll)values.clear()
                pending.forEach { (k,v)->if(v==null)values.remove(k)else values[k]=v }
                return if(outcomes.isEmpty())true else outcomes.removeAt(0)
            }
            override fun apply(){commit()}
            override fun putStringSet(key: String?,values: MutableSet<String>?): SharedPreferences.Editor=throw UnsupportedOperationException()
            override fun putInt(key: String?,value: Int): SharedPreferences.Editor=throw UnsupportedOperationException()
            override fun putLong(key: String?,value: Long): SharedPreferences.Editor=throw UnsupportedOperationException()
            override fun putFloat(key: String?,value: Float): SharedPreferences.Editor=throw UnsupportedOperationException()
            override fun putBoolean(key: String?,value: Boolean): SharedPreferences.Editor=throw UnsupportedOperationException()
        }
    }
    @Test fun RF06_preferencesAdapterWritesAndReadsExactPayload() {
        val prefs=Preferences();val store=PreferencesTransactionStorage(prefs)
        assertNull(store.read())
        store.write(legacy)
        assertEquals(legacy,store.read())
    }
    @Test fun RF06_wrongPreferenceTypeIsReportedWithoutChangingValue() {
        val prefs=Preferences().also { it.values[PreferencesTransactionStorage.KEY]=7 }
        assertThrows(RepositoryException::class.java) { PreferencesTransactionStorage(prefs).read() }
        assertEquals(7,prefs.values[PreferencesTransactionStorage.KEY])
    }
    @Test fun RF06_failedFirstSaveRemovesUnconfirmedCachedValueAndBlocksAdapter() {
        val prefs=Preferences(outcomes=mutableListOf(false,true));val store=PreferencesTransactionStorage(prefs)
        assertThrows(RepositoryException::class.java) { store.write(legacy) }
        assertFalse(prefs.contains(PreferencesTransactionStorage.KEY))
        assertThrows(RepositoryException::class.java) { store.read() }
    }
    @Test fun RF06_failedOverwriteRestoresPreviousPayloadAndNeverReportsSuccess() {
        val prefs=Preferences(legacy,mutableListOf(false,true));val store=PreferencesTransactionStorage(prefs)
        assertThrows(RepositoryException::class.java) { store.write("[]") }
        assertEquals(legacy,prefs.getString(PreferencesTransactionStorage.KEY,null))
        assertThrows(RepositoryException::class.java) { store.read() }
    }
    @Test fun DEF009_failedRollbackIsExplicitlyReportedAsRecoveryFailure() {
        val prefs=Preferences(legacy,mutableListOf(false,false));val store=PreferencesTransactionStorage(prefs)
        val error=assertThrows(RepositoryException::class.java) { store.write("[]") }
        assertTrue("El usuario debe conocer que tambien fallo la restauracion",error.message!!.contains("restaurar"))
        assertThrows(RepositoryException::class.java) { store.read() }
    }
}

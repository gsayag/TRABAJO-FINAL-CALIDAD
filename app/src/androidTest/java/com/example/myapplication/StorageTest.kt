package com.example.myapplication

import android.content.Context
import android.content.SharedPreferences
import androidx.test.platform.app.InstrumentationRegistry
import com.example.myapplication.data.*
import com.example.myapplication.model.TransactionType
import org.junit.Assert.*
import org.junit.Test
import java.util.UUID

class MemoryTransactionStorage(var raw: String? = null) : TransactionStorage {
    var failWrites = false
    override fun read() = raw
    override fun write(json: String) {
        if (failWrites) throw RepositoryException("Fallo simulado de guardado")
        raw = json
    }
}

class StorageTest {
    private val key = PreferencesTransactionStorage.KEY
    private val legacy = """[{"id":"old","type":"expense","amount":0.29,"category":"Transporte","description":"Taxi prueba","date":"2026-12-01"}]"""
    private fun add(repo: TransactionRepository, cents: Long = 29L) = repo.addTransaction(
        TransactionType.EXPENSE,cents,"Transporte","Taxi prueba","2026-12-01")

    @Test fun RF06_firstInstallAndExplicitEmptyArrayStayEmptyWithoutWrites() {
        for (raw in listOf(null,"[]")) {
            val store=MemoryTransactionStorage(raw)
            assertTrue(TransactionRepository(store).listTransactions().isEmpty())
            assertEquals(raw,store.raw)
        }
    }
    @Test fun DEF003_corruptAndIncompleteRecordsBlockAllMutations() {
        val fixtures=listOf("", "[{broken", "{}", "[{}]", legacy.replace("0.29","null"),
            legacy.replace("2026-12-01","2026-02-29"),legacy.replace("expense","unknown"),
            legacy.replace("0.29","0.001"))
        for (raw in fixtures) {
            val store=MemoryTransactionStorage(raw)
            val repo=TransactionRepository(store)
            assertThrows(raw,RepositoryException::class.java) { repo.listTransactions() }
            assertThrows(RepositoryException::class.java) { add(repo) }
            assertThrows(RepositoryException::class.java) { repo.deleteTransaction("old") }
            assertThrows(RepositoryException::class.java) { repo.resetToDemo() }
            assertEquals(raw,store.raw)
        }
    }
    @Test fun RF01_legacyReadIsExactAndDoesNotRewriteUntilMutation() {
        val store=MemoryTransactionStorage(legacy)
        val repo=TransactionRepository(store)
        assertEquals(29L,repo.listTransactions().single().amount)
        assertEquals(legacy,store.raw)
        add(repo,58)
        val restored=TransactionRepository(store).listTransactions()
        assertEquals(listOf(29L,58L),restored.map { it.amount })
        assertTrue(store.raw!!.contains("amountCents"))
        assertTrue(store.raw!!.contains("amount"))
    }
    @Test fun RF06_duplicateIdsAreRejectedWithoutReplacement() {
        val raw=legacy.dropLast(1)+","+legacy.drop(1)
        val store=MemoryTransactionStorage(raw)
        assertThrows(RepositoryException::class.java) { TransactionRepository(store).listTransactions() }
        assertEquals(raw,store.raw)
    }
    @Test fun RF06_inconsistentExactAndLegacyAmountsAreRejected() {
        val store=MemoryTransactionStorage(legacy.replace("0.29", "0.29,\"amountCents\":28"))
        assertThrows(RepositoryException::class.java) { TransactionRepository(store).listTransactions() }
    }
    @Test fun RF06_failedSaveNeverReturnsSuccessAndOriginalRemains() {
        val store=MemoryTransactionStorage(legacy).also { it.failWrites=true }
        assertThrows(RepositoryException::class.java) { add(TransactionRepository(store)) }
        assertEquals(legacy,store.raw)
    }
    @Test fun RF05_deleteOnlyChosenIdAndPersistAfterRecreation() {
        val store=MemoryTransactionStorage()
        val repo=TransactionRepository(store)
        val first=add(repo); val second=add(repo)
        assertNotEquals(first.id,second.id)
        repo.deleteTransaction(first.id)
        assertEquals(listOf(second),TransactionRepository(store).listTransactions())
    }
    @Test fun RF02_invalidRepositoryInputNeverWrites() {
        val store=MemoryTransactionStorage()
        val repo=TransactionRepository(store)
        for (cents in listOf(0L,-1L,10000000001L)) {
            assertThrows(IllegalArgumentException::class.java) { add(repo,cents) }
        }
        assertThrows(IllegalArgumentException::class.java) {
            repo.addTransaction(TransactionType.EXPENSE,1,"Unknown","abc","2026-12-01")
        }
        assertNull(store.raw)
    }
    @Test fun P10_twentyConsecutiveRealPreferenceWritesSurviveRepositoryRecreation() {
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        val prefs=context.getSharedPreferences("quality-cycles-"+UUID.randomUUID(),Context.MODE_PRIVATE)
        try {
            val expected=mutableMapOf<String,Long>()
            repeat(20) { index ->
                val repo=TransactionRepository(PreferencesTransactionStorage(prefs))
                val tx=add(repo,index+1L)
                expected[tx.id]=tx.amount
                val actual=TransactionRepository(PreferencesTransactionStorage(prefs)).listTransactions()
                assertEquals(expected,actual.associate { it.id to it.amount })
            }
        } finally { prefs.edit().clear().commit() }
    }
    @Test fun RF06_wrongPreferenceTypeIsReportedAndPreserved() {
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        val prefs=context.getSharedPreferences("quality-type-"+UUID.randomUUID(),Context.MODE_PRIVATE)
        try {
            assertTrue(prefs.edit().putInt(key,7).commit())
            assertThrows(RepositoryException::class.java) {
                TransactionRepository(PreferencesTransactionStorage(prefs)).listTransactions()
            }
            assertEquals(7,prefs.getInt(key,0))
        } finally { prefs.edit().clear().commit() }
    }
    @Test fun RF06_commitFalseIsReportedAndStoreBlocksFurtherAccess() {
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        val prefs=context.getSharedPreferences("quality-failure-"+UUID.randomUUID(),Context.MODE_PRIVATE)
        try {
            prefs.edit().putString(key,legacy).commit()
            val broken=object : SharedPreferences by prefs {
                override fun edit(): SharedPreferences.Editor {
                    val real=prefs.edit()
                    return object : SharedPreferences.Editor by real {
                        override fun putString(key: String?, value: String?): SharedPreferences.Editor {
                            real.putString(key,value)
                            return this
                        }
                        override fun commit(): Boolean { real.commit(); return false }
                    }
                }
            }
            val store=PreferencesTransactionStorage(broken)
            assertThrows(RepositoryException::class.java) { add(TransactionRepository(store)) }
            assertThrows(RepositoryException::class.java) { store.read() }
            assertEquals(legacy,prefs.getString(key,null))
        } finally { prefs.edit().clear().commit() }
    }
}

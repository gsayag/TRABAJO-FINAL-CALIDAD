package com.example.myapplication.data

import android.content.SharedPreferences

/** Small seam for deterministic read/write failure tests, not a second persistence system. */
interface TransactionStorage {
    fun read(): String?
    fun write(json: String)
}

class RepositoryException(message: String) : IllegalStateException(message)

class PreferencesTransactionStorage(private val prefs: SharedPreferences) : TransactionStorage {
    companion object { const val KEY = "fuga-mvp-transactions-v1" }
    private var failed = false

    override fun read(): String? {
        if (failed) throw RepositoryException("No se pudo confirmar el guardado. Reabre la aplicación y revisa los datos.")
        return try { prefs.getString(KEY, null) } catch (_: ClassCastException) {
            throw RepositoryException("El almacenamiento tiene un formato inválido. Los datos se conservaron.")
        }
    }

    override fun write(json: String) {
        val previous = read()
        if (!prefs.edit().putString(KEY, json).commit()) {
            // commit can change the in-memory cache even on disk failure; restore best effort and block.
            failed = true
            val editor = prefs.edit()
            if (previous == null) editor.remove(KEY) else editor.putString(KEY, previous)
            val restored = editor.commit()
            val message = if (restored) {
                "No se pudo guardar. Se restauró el valor anterior; reabre la aplicación y revisa los datos."
            } else {
                "No se pudo guardar ni restaurar el valor anterior. El almacenamiento requiere recuperación; no se permite continuar."
            }
            throw RepositoryException(message)
        }
    }
}

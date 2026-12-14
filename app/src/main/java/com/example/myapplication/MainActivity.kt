package com.example.myapplication

import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.ui.platform.testTag
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.myapplication.data.TransactionRepository
import com.example.myapplication.data.RepositoryException
import com.example.myapplication.domain.Dates
import java.time.Clock
import java.time.YearMonth
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import androidx.activity.compose.BackHandler
import com.example.myapplication.model.Transaction
import com.example.myapplication.ui.components.BottomNavBar
import com.example.myapplication.ui.components.Screen
import com.example.myapplication.ui.screens.AddTransactionScreen
import com.example.myapplication.ui.screens.CategoriesScreen
import com.example.myapplication.ui.screens.DashboardScreen
import com.example.myapplication.ui.screens.HistoryScreen
import com.example.myapplication.ui.theme.FugaBg
import com.example.myapplication.ui.theme.FugaGreen
import com.example.myapplication.ui.theme.MyApplicationTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MyApplicationTheme {
                MainApp()
            }
        }
    }
}

@Composable
fun MainApp(
    injectedRepository: TransactionRepository? = null,
    clock: Clock = Clock.systemDefaultZone(),
    onNotify: ((String) -> Unit)? = null
) {
    val context = LocalContext.current
    val repository = injectedRepository ?: remember { TransactionRepository(context) }
    val scope = rememberCoroutineScope()
    var currentRoute by rememberSaveable { mutableStateOf("dashboard") }
    val currentScreen = listOf(Screen.Dashboard, Screen.History, Screen.Add, Screen.Categories)
        .first { it.route == currentRoute }
    var periodText by rememberSaveable { mutableStateOf(Dates.period(clock).toString()) }
    val period = YearMonth.parse(periodText)
    var transactions by remember { mutableStateOf<List<Transaction>>(emptyList()) }
    var storageError by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(true) }

    fun notifyUser(message: String) {
        if (onNotify != null) {
            onNotify(message)
            return
        }
        android.os.Handler(android.os.Looper.getMainLooper()).post {
            Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
        }
    }

    fun perform(action: () -> Unit = {}, initial: Boolean = false, success: () -> Unit = {}) {
        if (loading && !initial) return
        loading = true
        scope.launch {
            try {
                val updated = withContext(Dispatchers.IO) {
                    action()
                    repository.listTransactions()
                }
                transactions = updated
                storageError = null
                success()
            } catch (e: RepositoryException) {
                storageError = e.message
            } catch (_: IllegalArgumentException) {
                storageError = "El movimiento no es válido. No se confirmó ningún cambio."
            } finally { loading = false }
        }
    }
    LaunchedEffect(repository) { perform(initial = true) }
    BackHandler(enabled = currentScreen != Screen.Dashboard) { currentRoute = Screen.Dashboard.route }

    Scaffold(
        modifier = Modifier
            .fillMaxSize()
            .background(FugaBg),
        topBar = {
            Column {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(58.dp)
                        .background(FugaBg)
                        .border(1.dp, Color(0xFF252B32))
                        .padding(horizontal = 22.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "◕ FUGA",
                        color = FugaGreen,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Black,
                        letterSpacing = 1.sp
                    )

                    Spacer(modifier = Modifier.weight(1f))

                    Text(
                        text = Dates.label(period).uppercase(java.util.Locale.forLanguageTag("es-PE")),
                        color = Color(0xFF879490),
                        fontSize = 10.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 1.2.sp
                    )

                    Spacer(modifier = Modifier.width(10.dp))

                    Box(
                        modifier = Modifier
                            .size(7.dp)
                            .clip(CircleShape)
                            .background(FugaGreen)
                    )
                }
                Row(modifier = Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    TextButton(enabled = !loading, onClick = { periodText = period.minusMonths(1).toString() }) {
                        Text("Mes anterior", color = FugaGreen)
                    }
                    Spacer(Modifier.weight(1f))
                    TextButton(enabled = !loading, onClick = { periodText = period.plusMonths(1).toString() }) {
                        Text("Mes siguiente", color = FugaGreen)
                    }
                }
            }
        },
        bottomBar = {
            BottomNavBar(
                currentScreen = currentScreen,
                onScreenSelected = { if (!loading) currentRoute = it.route }
            )
        },
        containerColor = FugaBg
    ) { innerPadding ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .background(FugaBg)
        ) {
            if (storageError != null) {
                Column(modifier = Modifier.padding(24.dp)) {
                    Text(storageError.orEmpty(), color = FugaGreen)
                    TextButton(onClick = { perform() }) { Text("Reintentar lectura") }
                }
            } else when (currentScreen) {
                is Screen.Dashboard -> {
                    DashboardScreen(
                        transactions = transactions,
                        period = period,
                        onNavigateToHistory = { currentRoute = Screen.History.route },
                        onNavigateToAdd = { currentRoute = Screen.Add.route }
                    )
                }
                is Screen.History -> {
                    HistoryScreen(
                        transactions = transactions,
                        onDeleteTransaction = { id ->
                            perform(action = { repository.deleteTransaction(id) }) {
                                notifyUser("Movimiento eliminado")
                            }
                        }
                    )
                }
                is Screen.Add -> {
                    AddTransactionScreen(
                        clock = clock,
                        onAddTransaction = { type, amount, category, description, date ->
                            perform(action = { repository.addTransaction(type, amount, category, description, date) }) {
                                notifyUser("Movimiento registrado correctamente")
                                currentRoute = Screen.History.route
                            }
                        }
                    )
                }
                is Screen.Categories -> {
                    CategoriesScreen(
                        transactions = transactions,
                        period = period
                    )
                }
            }
            if (loading) {
                Box(modifier = Modifier.fillMaxSize().background(FugaBg)
                    .testTag("loading").clickable(enabled = true, onClick = {})) {
                    CircularProgressIndicator(modifier = Modifier.align(Alignment.Center), color = FugaGreen)
                }
            }
        }
    }
}

package com.example.myapplication.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.myapplication.model.Transaction
import com.example.myapplication.ui.theme.FugaGreen
import com.example.myapplication.ui.theme.FugaMuted
import com.example.myapplication.ui.theme.FugaText

/** Shared presentation only; callers retain their screen texts and spacing. */
@Composable
fun ScreenHeading(eyebrow: String, title: String, description: String, bottom: Dp = 20.dp) {
    Text(eyebrow, color = FugaGreen, fontSize = 10.sp, fontWeight = FontWeight.Black,
        letterSpacing = 1.5.sp, modifier = Modifier.padding(bottom = 6.dp))
    Text(title, color = FugaText, fontSize = 28.sp, fontWeight = FontWeight.ExtraBold,
        modifier = Modifier.padding(bottom = 6.dp))
    Text(description, color = FugaMuted, fontSize = 12.sp, lineHeight = 19.sp,
        modifier = Modifier.padding(bottom = bottom))
}

@Composable
fun TransactionListPanel(items: List<Transaction>, emptyMessage: String,
                         onDelete: ((Transaction) -> Unit)? = null) {
    Box(Modifier.fillMaxWidth().clip(RoundedCornerShape(17.dp))
        .background(Color(0xFF181D23))
        .border(1.dp, Color(0xFF2B333A), RoundedCornerShape(17.dp))) {
        Column {
            if (items.isEmpty()) {
                Text(emptyMessage, color = FugaMuted, fontSize = 13.sp,
                    modifier = Modifier.padding(16.dp))
            } else {
                items.forEach { item ->
                    TransactionItem(item = item, canDelete = onDelete != null,
                        onDelete = { onDelete?.invoke(item) })
                }
            }
        }
    }
}

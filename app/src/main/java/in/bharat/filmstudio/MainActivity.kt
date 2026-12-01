package com.bharat.filmstudio

import android.os.Bundle
import android.content.Intent
import android.net.Uri
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.MediaType.Companion.toMediaType
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { FilmStudioScreen() }
    }
}

private val http = OkHttpClient.Builder()
    .connectTimeout(15, TimeUnit.SECONDS)
    .readTimeout(30, TimeUnit.SECONDS)
    .build()

@Composable
fun FilmStudioScreen() {
    var backend by remember { mutableStateOf("https://YOUR-BACKEND.example.com") }
    var script by remember { mutableStateOf("") }
    var title by remember { mutableStateOf("मेरी पहली फिल्म") }
    var characterNotes by remember { mutableStateOf("") }
    var visualNotes by remember { mutableStateOf("") }
    var status by remember { mutableStateOf("Backend address सेट करें।") }
    var busy by remember { mutableStateOf(false) }
    var jobId by remember { mutableStateOf("") }
    var progress by remember { mutableIntStateOf(0) }
    var videoUrl by remember { mutableStateOf("") }
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val scroll = rememberScrollState()
    MaterialTheme(colorScheme = lightColorScheme(
        primary = Color(0xFF173B68), background = Color(0xFFFFFFFF),
        surface = Color(0xFFFFFFFF)
    )) {
        Column(Modifier.fillMaxSize().verticalScroll(scroll).padding(20.dp)) {
            Text("BHARAT AI", fontSize = 13.sp, color = Color(0xFF667085), fontWeight = FontWeight.Bold)
            Text("FILM STUDIO", fontSize = 29.sp, fontWeight = FontWeight.ExtraBold, color = Color(0xFF14243A))
            Text("अपनी कहानी से फिल्म बनाने का स्टूडियो", color = Color(0xFF667085))
            Spacer(Modifier.height(22.dp))
            Text("Backend URL", fontWeight = FontWeight.SemiBold)
            OutlinedTextField(value = backend, onValueChange = { backend = it.trim() }, modifier = Modifier.fillMaxWidth(), singleLine = true, placeholder = { Text("https://your-worker.example.com") })
            Spacer(Modifier.height(14.dp))
            Text("फिल्म का नाम", fontWeight = FontWeight.SemiBold)
            OutlinedTextField(value = title, onValueChange = { title = it }, modifier = Modifier.fillMaxWidth(), singleLine = true)
            Spacer(Modifier.height(14.dp))
            Text("पूरी स्क्रिप्ट या कहानी", fontWeight = FontWeight.SemiBold)
            OutlinedTextField(value = script, onValueChange = { script = it }, modifier = Modifier.fillMaxWidth().heightIn(min = 180.dp), placeholder = { Text("यहाँ अपनी कहानी या पूरी स्क्रिप्ट लिखें…") })
            Spacer(Modifier.height(14.dp))
            Text("मुख्य किरदार और उनका रूप", fontWeight = FontWeight.SemiBold)
            OutlinedTextField(value = characterNotes, onValueChange = { characterNotes = it }, modifier = Modifier.fillMaxWidth(), placeholder = { Text("किरदारों के नाम, चेहरा/कपड़े की reference जानकारी…") })
            Spacer(Modifier.height(14.dp))
            Text("लोकेशन और visual continuity", fontWeight = FontWeight.SemiBold)
            OutlinedTextField(value = visualNotes, onValueChange = { visualNotes = it }, modifier = Modifier.fillMaxWidth(), placeholder = { Text("घर, सड़क, मौसम, समय, कैमरा और दृश्य शैली…") })
            Spacer(Modifier.height(14.dp))
            Text("फिल्म अवधि: 20 मिनट", fontWeight = FontWeight.Bold)
            Text("लक्ष्य: 2 घंटे • खर्च: ₹0 • लाइव-एक्शन", color = Color(0xFF475467))
            Spacer(Modifier.height(18.dp))
            Button(onClick = {
                scope.launch {
                    busy = true
                    status = "Backend से संपर्क हो रहा है…"
                    val result = withContext(Dispatchers.IO) {
                        runCatching {
                            val json = JSONObject().put("title", title).put("script", script).put("target_minutes", 20).put("style", "live_action").put("character_notes", characterNotes).put("visual_notes", visualNotes)
                            val req = Request.Builder().url(backend.trimEnd('/') + "/v1/jobs")
                                .post(json.toString().toRequestBody("application/json".toMediaType())).build()
                            http.newCall(req).execute().use { response ->
                                val body = response.body?.string().orEmpty()
                                if (!response.isSuccessful) error("HTTP ${response.code}: $body")
                                JSONObject(body)
                            }
                        }
                    }
                    result.onSuccess {
                        jobId = it.optString("job_id")
                        progress = it.optInt("progress", 0)
                        videoUrl = it.optString("video_url")
                        status = it.optString("message", "Job submit ho gaya.").ifBlank { "Job submit ho gaya." }
                    }.onFailure { status = "Submit nahi hua: ${it.message}" }
                    busy = false
                }
            }, enabled = !busy && script.isNotBlank() && backend.startsWith("https://"), modifier = Modifier.fillMaxWidth()) {
                Text(if (busy) "कृपया प्रतीक्षा करें…" else "20 मिनट की फिल्म का काम शुरू करें")
            }
            Spacer(Modifier.height(14.dp))
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp)) {
                    Text("Production स्थिति", fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(6.dp))
                    Text(status)
                    Text("प्रगति: $progress%")
                    if (videoUrl.isNotBlank()) {
                        Spacer(Modifier.height(8.dp))
                        Button(onClick = { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(videoUrl))) }) {
                            Text("तैयार फिल्म खोलें")
                        }
                    }
                    if (jobId.isNotBlank()) {
                Text("Job ID: $jobId", color = Color(0xFF173B68))
                Spacer(Modifier.height(8.dp))
                OutlinedButton(onClick = {
                    scope.launch {
                        busy = true
                        val result = withContext(Dispatchers.IO) {
                            runCatching {
                                val req = Request.Builder().url(backend.trimEnd('/') + "/v1/jobs/" + jobId).get().build()
                                http.newCall(req).execute().use { response ->
                                    val body = response.body?.string().orEmpty()
                                    if (!response.isSuccessful) error("HTTP ${response.code}: $body")
                                    JSONObject(body)
                                }
                            }
                        }
                        result.onSuccess {
                            progress = it.optInt("progress", progress)
                            videoUrl = it.optString("video_url", videoUrl)
                            status = it.optString("status") + " • " + it.optString("message")
                        }.onFailure { status = "Status nahi mila: ${it.message}" }
                        busy = false
                    }
                }, enabled = !busy) { Text("स्थिति अपडेट करें") }
            }
                }
            }
            Spacer(Modifier.height(16.dp))
            Text("ज़रूरी जानकारी", fontWeight = FontWeight.Bold)
            Text("यह शुरुआती Android client है। असली वीडियो बनाने के लिए backend पर GPU worker और मॉडल लगाना आवश्यक है। अभी कोई GPU सेवा या मुफ्त API अपने-आप जुड़ी हुई नहीं है; इसलिए यह build फिल्म तैयार होने का दावा नहीं करता।")
        }
    }
}

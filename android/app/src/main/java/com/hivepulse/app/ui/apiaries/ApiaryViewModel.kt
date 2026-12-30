package com.hivepulse.app.ui.apiaries

import com.hivepulse.app.ui.common.displayMessage
import android.content.Context
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.R
import com.hivepulse.app.data.api.ApiaryOut
import com.hivepulse.app.data.repository.ApiaryRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ApiaryListState(
    val apiaries: List<ApiaryOut> = emptyList(),
    val isLoading: Boolean = false,
    val error: String? = null
)

@HiltViewModel
class ApiaryViewModel @Inject constructor(
    private val repo: ApiaryRepository,
    @ApplicationContext private val context: Context
) : ViewModel() {

    private val _state = MutableStateFlow(ApiaryListState())
    val state = _state.asStateFlow()

    init { load() }

    fun load() = viewModelScope.launch {
        _state.update { it.copy(isLoading = true, error = null) }
        // The stored list first: the spinner is only for a phone that has nothing to show (#866).
        if (_state.value.apiaries.isEmpty()) {
            val cached = runCatching { repo.cached() }.getOrDefault(emptyList())
            if (cached.isNotEmpty()) _state.update { it.copy(apiaries = cached) }
        }
        runCatching { repo.list() }
            .onSuccess { list -> _state.update { it.copy(isLoading = false, apiaries = list) } }
            .onFailure { e  -> _state.update { it.copy(isLoading = false, error = e.displayMessage()) } }
    }

    fun create(name: String, description: String?, lat: Double?, lon: Double?, address: String?, isPublic: Boolean, onDone: (String) -> Unit) =
        viewModelScope.launch {
            _state.update { it.copy(error = null) }
            runCatching { repo.create(name, description, lat, lon, address, isPublic) }
                .onSuccess { a -> _state.update { it.copy(apiaries = it.apiaries + a) }; onDone(a.id) }
                .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
        }

    fun update(id: String, name: String, description: String?, lat: Double?, lon: Double?, address: String?, isPublic: Boolean, onDone: () -> Unit) =
        viewModelScope.launch {
            runCatching { repo.update(id, name, description, lat, lon, address, isPublic) }
                .onSuccess { updated ->
                    _state.update { it.copy(apiaries = it.apiaries.map { a -> if (a.id == id) updated else a }) }
                    onDone()
                }
                .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
        }

    fun delete(id: String) = viewModelScope.launch {
        runCatching { repo.delete(id) }
            .onSuccess { _state.update { it.copy(apiaries = it.apiaries.filter { a -> a.id != id }) } }
            .onFailure { e ->
                val msg = if (e.message == "has_hives")
                    context.getString(R.string.error_apiary_has_hives)
                else
                    e.displayMessage()
                _state.update { it.copy(error = msg) }
            }
    }

    fun clearError() = _state.update { it.copy(error = null) }
}

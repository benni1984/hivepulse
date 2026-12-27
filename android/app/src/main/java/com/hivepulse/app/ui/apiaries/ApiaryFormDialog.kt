package com.hivepulse.app.ui.apiaries

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.hivepulse.app.R
import com.hivepulse.app.ui.common.asErrorText
import com.hivepulse.app.data.api.isOwner
import com.hivepulse.app.ui.onboarding.tourAnchor
import com.hivepulse.app.ui.onboarding.TourAnchors

@Composable
fun ApiaryFormDialog(
    initial: com.hivepulse.app.data.api.ApiaryOut? = null,
    onConfirm: (String, String?, Double?, Double?, String?, Boolean) -> Unit,
    onDismiss: () -> Unit,
    /** Why the last save was refused. Shown here, because the dialog covers the banner the list would show it in (#652). */
    error: String? = null,
) {
    var name        by remember { mutableStateOf(initial?.name ?: "") }
    var description by remember { mutableStateOf(initial?.description ?: "") }
    var address     by remember { mutableStateOf(initial?.address ?: "") }
    var isPublic    by remember { mutableStateOf(initial?.isPublic ?: false) }
    // Whether the apiary appears on the public map is the owner's decision alone: it exposes the
    // location of something a collaborator was only asked to help look after.
    val canChangePublic = initial?.isOwner ?: true

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(if (initial == null) stringResource(R.string.action_new_apiary) else stringResource(R.string.action_edit_apiary)) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = name, onValueChange = { name = it },
                    label = { Text(stringResource(R.string.field_name)) },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth().tourAnchor(TourAnchors.APIARY_NAME))
                OutlinedTextField(value = description, onValueChange = { description = it },
                    label = { Text(stringResource(R.string.field_description)) },
                    modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = address, onValueChange = { address = it },
                    label = { Text(stringResource(R.string.field_address)) },
                    singleLine = true, modifier = Modifier.fillMaxWidth())

                if (canChangePublic) Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(stringResource(R.string.field_show_on_public_map), style = MaterialTheme.typography.bodyMedium)
                        Text(stringResource(R.string.field_show_on_public_map_hint), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Switch(checked = isPublic, onCheckedChange = { isPublic = it }, modifier = Modifier.testTag("apiaryPublicSwitch"))
                }

                error?.let {
                    Text(it.asErrorText(), color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium,
                        modifier = Modifier.testTag("dialogError"))
                }
            }
        },
        confirmButton = {
            TextButton(
                onClick  = { onConfirm(name, description.ifBlank { null }, null, null, address.ifBlank { null }, isPublic) },
                enabled  = name.isNotBlank(),
                modifier = Modifier.tourAnchor(TourAnchors.APIARY_SAVE),
            ) { Text(stringResource(R.string.action_save)) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text(stringResource(R.string.action_cancel)) } }
    )
}

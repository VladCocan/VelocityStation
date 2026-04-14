'use server';

import { revalidatePath } from 'next/cache';

import { ApiRequestError, mutateApi } from '../lib/api';

function asString(value: FormDataEntryValue | null): string {
  return typeof value === 'string' ? value.trim() : '';
}

function asOptionalString(value: FormDataEntryValue | null): string | null {
  const parsedValue = asString(value);
  return parsedValue ? parsedValue : null;
}

function asNumber(value: FormDataEntryValue | null): number | null {
  const parsedValue = asString(value);
  if (!parsedValue) {
    return null;
  }

  const numericValue = Number(parsedValue);
  return Number.isFinite(numericValue) ? numericValue : null;
}

function revalidateDashboard(): void {
  revalidatePath('/dashboard');
  revalidatePath('/account');
}

async function runCharacterSyncAction(path: string): Promise<void> {
  try {
    await mutateApi(path, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  } catch (error) {
    if (error instanceof ApiRequestError && error.status === 400) {
      revalidateDashboard();
      return;
    }
    throw error;
  }

  revalidateDashboard();
}

export async function createWatchlistAction(formData: FormData): Promise<void> {
  const name = asString(formData.get('name'));
  if (!name) {
    return;
  }

  await mutateApi('/api/v1/watchlists', {
    method: 'POST',
    body: JSON.stringify({
      name,
      description: asOptionalString(formData.get('description')),
    }),
  });
  revalidateDashboard();
}

export async function deleteWatchlistAction(formData: FormData): Promise<void> {
  const watchlistId = asNumber(formData.get('watchlist_id'));
  if (!watchlistId) {
    return;
  }

  await mutateApi(`/api/v1/watchlists/${watchlistId}`, { method: 'DELETE' });
  revalidateDashboard();
}

export async function addWatchlistItemAction(formData: FormData): Promise<void> {
  const watchlistId = asNumber(formData.get('watchlist_id'));
  const itemTypeId = asNumber(formData.get('item_type_id'));
  if (!watchlistId || !itemTypeId) {
    return;
  }

  await mutateApi(`/api/v1/watchlists/${watchlistId}/items`, {
    method: 'POST',
    body: JSON.stringify({
      item_type_id: itemTypeId,
      notes: asOptionalString(formData.get('notes')),
    }),
  });
  revalidateDashboard();
}

export async function removeWatchlistItemAction(formData: FormData): Promise<void> {
  const watchlistId = asNumber(formData.get('watchlist_id'));
  const watchlistItemId = asNumber(formData.get('watchlist_item_id'));
  if (!watchlistId || !watchlistItemId) {
    return;
  }

  await mutateApi(`/api/v1/watchlists/${watchlistId}/items/${watchlistItemId}`, {
    method: 'DELETE',
  });
  revalidateDashboard();
}

export async function saveCurrentFilterAction(formData: FormData): Promise<void> {
  const name = asString(formData.get('name'));
  if (!name) {
    return;
  }

  await mutateApi('/api/v1/saved-filters', {
    method: 'POST',
    body: JSON.stringify({
      name,
      filter_json: {
        item_name: asOptionalString(formData.get('item_name')),
        source_station_name: asOptionalString(formData.get('source_station_name')),
        destination_station_name: asOptionalString(formData.get('destination_station_name')),
        min_estimated_profit: asOptionalString(formData.get('min_estimated_profit')),
        min_margin_percent: asOptionalString(formData.get('min_margin_percent')),
        limit: asNumber(formData.get('limit')) ?? 10,
      },
    }),
  });
  revalidateDashboard();
}

export async function deleteSavedFilterAction(formData: FormData): Promise<void> {
  const savedFilterId = asNumber(formData.get('saved_filter_id'));
  if (!savedFilterId) {
    return;
  }

  await mutateApi(`/api/v1/saved-filters/${savedFilterId}`, { method: 'DELETE' });
  revalidateDashboard();
}

export async function createAlertRuleFromFiltersAction(formData: FormData): Promise<void> {
  const name = asString(formData.get('name'));
  if (!name) {
    return;
  }

  await mutateApi('/api/v1/alerts/rules', {
    method: 'POST',
    body: JSON.stringify({
      name,
      rule_json: {
        min_estimated_profit: asOptionalString(formData.get('min_estimated_profit')),
        min_margin_percent: asOptionalString(formData.get('min_margin_percent')),
      },
    }),
  });
  revalidateDashboard();
}

export async function toggleAlertRuleAction(formData: FormData): Promise<void> {
  const ruleId = asNumber(formData.get('rule_id'));
  const nextState = asString(formData.get('is_enabled')) === 'true';
  if (!ruleId) {
    return;
  }

  await mutateApi(`/api/v1/alerts/rules/${ruleId}`, {
    method: 'PATCH',
    body: JSON.stringify({ is_enabled: nextState }),
  });
  revalidateDashboard();
}

export async function deleteAlertRuleAction(formData: FormData): Promise<void> {
  const ruleId = asNumber(formData.get('rule_id'));
  if (!ruleId) {
    return;
  }

  await mutateApi(`/api/v1/alerts/rules/${ruleId}`, { method: 'DELETE' });
  revalidateDashboard();
}

export async function evaluateAlertsAction(): Promise<void> {
  await mutateApi('/api/v1/alerts/evaluate', {
    method: 'POST',
    body: JSON.stringify({ scope_type: 'default' }),
  });
  revalidateDashboard();
}

export async function markAlertReadAction(formData: FormData): Promise<void> {
  const alertId = asNumber(formData.get('alert_id'));
  if (!alertId) {
    return;
  }

  await mutateApi(`/api/v1/alerts/${alertId}/read`, {
    method: 'PATCH',
    body: JSON.stringify({ is_read: true }),
  });
  revalidateDashboard();
}

export async function markAllAlertsReadAction(): Promise<void> {
  await mutateApi('/api/v1/alerts/read-all', {
    method: 'PATCH',
    body: JSON.stringify({ scope_type: 'default' }),
  });
  revalidateDashboard();
}

export async function syncWalletAction(): Promise<void> {
  await runCharacterSyncAction('/api/v1/characters/sync/wallet');
}

export async function syncOrdersAction(): Promise<void> {
  await runCharacterSyncAction('/api/v1/characters/sync/orders');
}

export async function syncAssetsAction(): Promise<void> {
  await runCharacterSyncAction('/api/v1/characters/sync/assets');
}

export async function unlinkCharacterAction(formData: FormData): Promise<void> {
  const linkedCharacterId = asNumber(formData.get('linked_character_id'));
  if (!linkedCharacterId) {
    return;
  }

  await mutateApi(`/api/v1/eve-sso/characters/${linkedCharacterId}`, {
    method: 'DELETE',
  });
  revalidateDashboard();
}

export async function createNotificationChannelAction(
  formData: FormData
): Promise<void> {
  const channelType = asString(formData.get('channel_type'));
  const destination = asString(formData.get('destination'));
  if (!channelType || !destination) {
    return;
  }

  await mutateApi('/api/v1/notifications/channels', {
    method: 'POST',
    body: JSON.stringify({ channel_type: channelType, destination }),
  });
  revalidateDashboard();
}

export async function deleteNotificationChannelAction(
  formData: FormData
): Promise<void> {
  const channelId = asNumber(formData.get('channel_id'));
  if (!channelId) {
    return;
  }

  await mutateApi(`/api/v1/notifications/channels/${channelId}`, {
    method: 'DELETE',
  });
  revalidateDashboard();
}

export async function updateNotificationPreferencesAction(
  formData: FormData
): Promise<void> {
  await mutateApi('/api/v1/notifications/preferences', {
    method: 'PATCH',
    body: JSON.stringify({
      in_app_enabled: asString(formData.get('in_app_enabled')) === 'true',
      email_enabled: asString(formData.get('email_enabled')) === 'true',
      webhook_enabled: asString(formData.get('webhook_enabled')) === 'true',
    }),
  });
  revalidateDashboard();
}

export async function processNotificationsAction(): Promise<void> {
  await mutateApi('/api/v1/notifications/process', { method: 'POST' });
  revalidateDashboard();
}
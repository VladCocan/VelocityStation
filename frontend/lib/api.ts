import { cookies } from 'next/headers';

export type HealthResponse = {
  status: string;
  service: string;
  environment: string;
  dependencies: Array<{
    name: string;
    status: string;
  }>;
};

export type User = {
  id: number;
  email: string;
  display_name: string;
  groups: string[];
  is_admin: boolean;
  is_active: boolean;
  onboarding_completed: boolean;
  created_at: string;
};

export type AuthStatusResponse = {
  authenticated: boolean;
  user: User | null;
};

export type AuthResponse = {
  user: User;
  session: {
    session_token: string;
    expires_at: string;
  };
};

export type OpportunityRow = {
  id: number;
  snapshot_id: number;
  item_type_id: number;
  item_name: string;
  source_station_name: string;
  source_region_id: number | null;
  source_region_name: string | null;
  destination_station_name: string;
  destination_region_id: number | null;
  destination_region_name: string | null;
  buy_price: string;
  sell_price: string;
  gross_margin: string;
  margin_percent: string;
  estimated_profit: string;
  available_volume: number;
  confidence_score: string | null;
  daily_volume_estimate: string | null;
  trend_percent: string | null;
  turnover_estimate: string | null;
  competition_score: string | null;
  stale_score: string | null;
  volatility_score: string | null;
  composite_score: string | null;
  ranking_explanation: string[];
  recorded_at: string;
};

export type OpportunityListResponse = {
  snapshot_id: number | null;
  total: number;
  limit: number;
  offset: number;
  items: OpportunityRow[];
};

export type OpportunityHistoryResponse = {
  item_type_id: number;
  source_region_id: number | null;
  destination_region_id: number | null;
  total: number;
  items: Array<{
    snapshot_id: number;
    estimated_profit: string;
    margin_percent: string;
    available_volume: number;
    confidence_score: string | null;
    composite_score: string | null;
    recorded_at: string;
  }>;
};

export type LatestSnapshotResponse = {
  snapshot_id: number;
  source: string;
  region_name: string | null;
  snapshot_at: string;
  notes: string | null;
  summary_count: number;
  summaries: Array<{
    station_name: string;
    system_name: string;
    item_name: string;
    buy_price_max: string | null;
    sell_price_min: string | null;
    spread_percent: string | null;
    buy_volume: number;
    sell_volume: number;
  }>;
};

export type DashboardFilters = {
  itemName: string;
  sourceStation: string;
  destinationStation: string;
  minProfit: string;
  minMargin: string;
  limit: string;
};

export type WatchlistItem = {
  id: number;
  item_type_id: number;
  eve_type_id: number;
  item_name: string;
  group_name: string | null;
  category_name: string | null;
  notes: string | null;
  created_at: string;
};

export type Watchlist = {
  id: number;
  name: string;
  description: string | null;
  scope_type: string;
  created_at: string;
  updated_at: string;
  items: WatchlistItem[];
};

export type WatchlistListResponse = {
  total: number;
  items: Watchlist[];
};

export type SavedFilterPayload = {
  item_name?: string | null;
  source_station_name?: string | null;
  destination_station_name?: string | null;
  min_estimated_profit?: string | null;
  min_margin_percent?: string | null;
  limit: number;
};

export type SavedFilter = {
  id: number;
  name: string;
  scope_type: string;
  filter_json: SavedFilterPayload;
  created_at: string;
  updated_at: string;
};

export type SavedFilterListResponse = {
  total: number;
  items: SavedFilter[];
};

export type AlertRuleConditions = {
  min_estimated_profit?: string | null;
  min_margin_percent?: string | null;
  max_capital_required?: string | null;
  min_daily_volume?: string | null;
  min_profit_per_m3?: string | null;
  item_type_ids: number[];
  source_region_id?: number | null;
  target_region_id?: number | null;
};

export type AlertRule = {
  id: number;
  name: string;
  is_enabled: boolean;
  scope_type: string;
  rule_json: AlertRuleConditions;
  last_evaluated_at: string | null;
  created_at: string;
  updated_at: string;
};

export type AlertRuleListResponse = {
  total: number;
  items: AlertRule[];
};

export type GeneratedAlertPayload = {
  item_name: string;
  source_station_name: string;
  destination_station_name: string;
  source_region_name: string | null;
  target_region_name: string | null;
  estimated_profit: string;
  margin_percent: string;
  capital_required: string;
  daily_volume_estimate?: string | null;
  profit_per_m3?: string | null;
};

export type GeneratedAlert = {
  id: number;
  alert_rule_id: number;
  alert_rule_name: string;
  snapshot_id: number | null;
  item_type_id: number;
  item_name: string;
  source_region_id: number | null;
  source_region_name: string | null;
  target_region_id: number | null;
  target_region_name: string | null;
  payload_json: GeneratedAlertPayload;
  triggered_at: string;
  is_read: boolean;
};

export type GeneratedAlertListResponse = {
  total: number;
  limit: number;
  offset: number;
  items: GeneratedAlert[];
};

export type BillingOverview = {
  current_plan_code: string;
  current_plan_label: string;
  subscription_status: string;
  current_period_end: string | null;
  plans: Array<{
    code: string;
    label: string;
    price_label: string;
    features: Array<{
      feature_code: string;
      is_enabled: boolean;
      limit_value: number | null;
    }>;
  }>;
  entitlements: Array<{
    feature_code: string;
    is_enabled: boolean;
    limit_value: number | null;
  }>;
};

export type LinkedCharacter = {
  id: number;
  character_id: number;
  character_name: string;
  corporation_name: string | null;
  scopes: string[];
  access_token_expires_at: string | null;
  is_active: boolean;
  created_at: string;
};

export type LinkedCharacterListResponse = {
  total: number;
  items: LinkedCharacter[];
};

export type CharacterTradingContextSummary = {
  linked_characters: number;
  total_wallet_balance: string;
  active_order_count: number;
  trade_relevant_asset_count: number;
  synced_character_names: string[];
  last_wallet_sync_at: string | null;
  last_orders_sync_at: string | null;
  last_assets_sync_at: string | null;
};

export type EveSsoConnectResponse = {
  authorize_url: string;
  provider: string;
};

export type NotificationPreferenceResponse = {
  in_app_enabled: boolean;
  email_enabled: boolean;
  webhook_enabled: boolean;
  updated_at: string;
};

export type NotificationChannel = {
  id: number;
  channel_type: string;
  destination: string;
  is_enabled: boolean;
  created_at: string;
  updated_at: string;
};

export type NotificationChannelListResponse = {
  total: number;
  items: NotificationChannel[];
};

export type NotificationDeliveryListResponse = {
  total: number;
  items: Array<{
    id: number;
    channel_type: string;
    status: string;
    attempt_count: number;
    delivered_at: string | null;
    last_error: string | null;
    created_at: string;
  }>;
};

export type AdminRecentUser = {
  id: number;
  email: string;
  display_name: string;
  groups: string[];
  is_active: boolean;
  created_at: string;
};

export type AdminDashboardOverview = {
  total_users: number;
  active_users: number;
  admin_users: number;
  active_sessions: number;
  linked_characters: number;
  active_subscriptions: number;
  pending_notifications: number;
  recent_users: AdminRecentUser[];
};

export type AdminEsiConfigCheck = {
  selected_provider: string;
  live_ready: boolean;
  issues: string[];
  configured_region_ids: number[];
  configured_region_names: string[];
  configured_item_type_ids: number[];
  fallback_item_type_count: number;
  item_source: string;
  ingestion_mode: string;
  max_pages: number;
  batch_size: number;
};

export type AdminEsiStatus = {
  selected_provider: string;
  base_url: string;
  user_agent: string;
  timeout_seconds: number;
  connectivity_ok: boolean;
  status_code: number | null;
  status_message: string;
};

const apiBaseUrl = process.env.INTERNAL_API_BASE_URL ?? 'http://backend:8000';
const apiTimeoutMs = 5000;

export class ApiRequestError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = 'ApiRequestError';
    this.status = status;
  }
}

function matchesFallback(
  fallbackStatus: number | number[] | undefined,
  status: number
): boolean {
  if (fallbackStatus === undefined) {
    return false;
  }
  return Array.isArray(fallbackStatus)
    ? fallbackStatus.includes(status)
    : fallbackStatus === status;
}

async function authHeaders(init?: RequestInit): Promise<Headers> {
  const headers = new Headers(init?.headers);
  if (init?.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const sessionToken = cookies().get('vs_session_token')?.value;
  if (sessionToken && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${sessionToken}`);
  }
  return headers;
}

async function fetchApi<T>(
  path: string,
  fallbackStatus?: number | number[],
  init?: RequestInit
): Promise<T | null> {
  const headers = await authHeaders(init);

  const response = await fetch(`${apiBaseUrl}${path}`, {
    cache: 'no-store',
    signal: AbortSignal.timeout(apiTimeoutMs),
    ...init,
    headers,
  });

  if (matchesFallback(fallbackStatus, response.status)) {
    return null;
  }

  if (!response.ok) {
    throw new ApiRequestError(
      `API request failed: ${response.status} ${response.statusText}`,
      response.status
    );
  }

  if (response.status === 204) {
    return null;
  }

  return (await response.json()) as T;
}

export async function mutateApi<T>(
  path: string,
  init: RequestInit
): Promise<T | null> {
  return fetchApi<T>(path, undefined, init);
}

export async function getBackendHealth(): Promise<HealthResponse | null> {
  try {
    return await fetchApi<HealthResponse>('/health');
  } catch {
    return null;
  }
}

export async function getAuthStatus(): Promise<AuthStatusResponse> {
  const response = await fetchApi<AuthStatusResponse>('/api/v1/auth/me', 401);
  return response ?? { authenticated: false, user: null };
}

export async function getLatestSnapshot(): Promise<LatestSnapshotResponse | null> {
  return fetchApi<LatestSnapshotResponse>('/api/v1/market/snapshots/latest', 404);
}

export async function getOpportunities(
  filters: DashboardFilters
): Promise<OpportunityListResponse> {
  const params = new URLSearchParams();

  if (filters.itemName) {
    params.set('item_name', filters.itemName);
  }
  if (filters.sourceStation) {
    params.set('source_station_name', filters.sourceStation);
  }
  if (filters.destinationStation) {
    params.set('destination_station_name', filters.destinationStation);
  }
  if (filters.minProfit) {
    params.set('min_estimated_profit', filters.minProfit);
  }
  if (filters.minMargin) {
    params.set('min_margin_percent', filters.minMargin);
  }
  if (filters.limit) {
    params.set('limit', filters.limit);
  }

  const query = params.toString();
  const path = query ? `/api/v1/opportunities?${query}` : '/api/v1/opportunities';
  const response = await fetchApi<OpportunityListResponse>(path);

  if (response === null) {
    throw new Error('Opportunities response was unexpectedly empty');
  }

  return response;
}

export async function getOpportunityHistory(
  itemTypeId: number,
  sourceRegionId?: number | null,
  destinationRegionId?: number | null
): Promise<OpportunityHistoryResponse | null> {
  const params = new URLSearchParams({ item_type_id: String(itemTypeId) });
  if (sourceRegionId) {
    params.set('source_region_id', String(sourceRegionId));
  }
  if (destinationRegionId) {
    params.set('destination_region_id', String(destinationRegionId));
  }
  return fetchApi<OpportunityHistoryResponse>(
    `/api/v1/opportunities/history?${params.toString()}`,
    404
  );
}

export async function getWatchlists(): Promise<WatchlistListResponse> {
  const response = await fetchApi<WatchlistListResponse>('/api/v1/watchlists');
  if (response === null) {
    throw new Error('Watchlists response was unexpectedly empty');
  }
  return response;
}

export async function getSavedFilters(): Promise<SavedFilterListResponse> {
  const response = await fetchApi<SavedFilterListResponse>('/api/v1/saved-filters');
  if (response === null) {
    throw new Error('Saved filters response was unexpectedly empty');
  }
  return response;
}

export async function getAlertRules(): Promise<AlertRuleListResponse> {
  const response = await fetchApi<AlertRuleListResponse>('/api/v1/alerts/rules');
  if (response === null) {
    throw new Error('Alert rules response was unexpectedly empty');
  }
  return response;
}

export async function getAlerts(): Promise<GeneratedAlertListResponse> {
  const response = await fetchApi<GeneratedAlertListResponse>('/api/v1/alerts');
  if (response === null) {
    throw new Error('Alerts response was unexpectedly empty');
  }
  return response;
}

export async function getBillingOverview(): Promise<BillingOverview | null> {
  return fetchApi<BillingOverview>('/api/v1/billing/overview', 401);
}

export async function getLinkedCharacters(): Promise<LinkedCharacterListResponse> {
  const response = await fetchApi<LinkedCharacterListResponse>('/api/v1/eve-sso/characters');
  if (response === null) {
    throw new Error('Linked characters response was unexpectedly empty');
  }
  return response;
}

export async function getCharacterContext(): Promise<CharacterTradingContextSummary | null> {
  return fetchApi<CharacterTradingContextSummary>('/api/v1/characters/context', [400, 404]);
}

export async function getSsoConnectUrl(): Promise<EveSsoConnectResponse | null> {
  return fetchApi<EveSsoConnectResponse>('/api/v1/eve-sso/connect-url', [400, 404]);
}

export async function getNotificationPreferences(): Promise<NotificationPreferenceResponse> {
  const response = await fetchApi<NotificationPreferenceResponse>('/api/v1/notifications/preferences');
  if (response === null) {
    throw new Error('Notification preferences response was unexpectedly empty');
  }
  return response;
}

export async function getAdminOverview(): Promise<AdminDashboardOverview | null> {
  return fetchApi<AdminDashboardOverview>('/api/v1/admin/overview', [401, 403]);
}

export async function getAdminEsiConfigCheck(): Promise<AdminEsiConfigCheck | null> {
  return fetchApi<AdminEsiConfigCheck>('/api/v1/admin/esi/config-check', [401, 403]);
}

export async function getAdminEsiStatus(): Promise<AdminEsiStatus | null> {
  return fetchApi<AdminEsiStatus>('/api/v1/admin/esi/status', [401, 403]);
}

export async function getNotificationChannels(): Promise<NotificationChannelListResponse> {
  const response = await fetchApi<NotificationChannelListResponse>('/api/v1/notifications/channels');
  if (response === null) {
    throw new Error('Notification channels response was unexpectedly empty');
  }
  return response;
}

export async function getNotificationDeliveries(): Promise<NotificationDeliveryListResponse> {
  const response = await fetchApi<NotificationDeliveryListResponse>('/api/v1/notifications/deliveries');
  if (response === null) {
    throw new Error('Notification deliveries response was unexpectedly empty');
  }
  return response;
}

import Link from 'next/link';
import { redirect } from 'next/navigation';

import { completeOnboardingAction, logoutAction, startCheckoutAction } from '../auth-actions';
import {
  addWatchlistItemAction,
  createAlertRuleFromFiltersAction,
  createNotificationChannelAction,
  createWatchlistAction,
  deleteAlertRuleAction,
  deleteNotificationChannelAction,
  deleteSavedFilterAction,
  deleteWatchlistAction,
  evaluateAlertsAction,
  markAlertReadAction,
  markAllAlertsReadAction,
  processNotificationsAction,
  removeWatchlistItemAction,
  saveCurrentFilterAction,
  syncAssetsAction,
  syncOrdersAction,
  syncWalletAction,
  toggleAlertRuleAction,
  unlinkCharacterAction,
  updateNotificationPreferencesAction,
} from '../persistence-actions';
import {
  DashboardFilters,
  getAlertRules,
  getAlerts,
  getAuthStatus,
  getBackendHealth,
  getBillingOverview,
  getCharacterContext,
  getLatestSnapshot,
  getLinkedCharacters,
  getNotificationChannels,
  getNotificationDeliveries,
  getNotificationPreferences,
  getOpportunities,
  getOpportunityHistory,
  getSavedFilters,
  getSsoConnectUrl,
  getWatchlists,
} from '../../lib/api';
import { formatCompactIsk, formatIsk, formatPercent, formatTimestamp } from '../../lib/format';

type DashboardPageProps = {
  searchParams?: {
    item_name?: string;
    source_station_name?: string;
    destination_station_name?: string;
    min_estimated_profit?: string;
    min_margin_percent?: string;
    limit?: string;
  };
};

function getFilters(searchParams?: DashboardPageProps['searchParams']): DashboardFilters {
  return {
    itemName: searchParams?.item_name ?? '',
    sourceStation: searchParams?.source_station_name ?? '',
    destinationStation: searchParams?.destination_station_name ?? '',
    minProfit: searchParams?.min_estimated_profit ?? '1000',
    minMargin: searchParams?.min_margin_percent ?? '',
    limit: searchParams?.limit ?? '10',
  };
}

function buildSavedFilterHref(filter: {
  item_name?: string | null;
  source_station_name?: string | null;
  destination_station_name?: string | null;
  min_estimated_profit?: string | null;
  min_margin_percent?: string | null;
  limit: number;
}): string {
  const params = new URLSearchParams();
  if (filter.item_name) params.set('item_name', filter.item_name);
  if (filter.source_station_name) params.set('source_station_name', filter.source_station_name);
  if (filter.destination_station_name) params.set('destination_station_name', filter.destination_station_name);
  if (filter.min_estimated_profit) params.set('min_estimated_profit', filter.min_estimated_profit);
  if (filter.min_margin_percent) params.set('min_margin_percent', filter.min_margin_percent);
  params.set('limit', String(filter.limit));
  return `/dashboard?${params.toString()}`;
}

export default async function DashboardPage({ searchParams }: DashboardPageProps) {
  const auth = await getAuthStatus();
  if (!auth.authenticated || !auth.user) {
    redirect('/login');
  }

  const filters = getFilters(searchParams);
  const [
    health,
    latestSnapshot,
    opportunities,
    watchlists,
    savedFilters,
    alertRules,
    alerts,
    billing,
    linkedCharacters,
    characterContext,
    notificationPreferences,
    notificationChannels,
    notificationDeliveries,
    ssoConnect,
  ] = await Promise.all([
    getBackendHealth(),
    getLatestSnapshot(),
    getOpportunities(filters),
    getWatchlists(),
    getSavedFilters(),
    getAlertRules(),
    getAlerts(),
    getBillingOverview(),
    getLinkedCharacters(),
    getCharacterContext(),
    getNotificationPreferences(),
    getNotificationChannels(),
    getNotificationDeliveries(),
    getSsoConnectUrl(),
  ]);
  const hasLinkedCharacter = linkedCharacters.total > 0;

  const topOpportunity = opportunities.items[0] ?? null;
  const history = topOpportunity
    ? await getOpportunityHistory(
        topOpportunity.item_type_id,
        topOpportunity.source_region_id,
        topOpportunity.destination_region_id
      )
    : null;

  return (
    <main className="terminal-grid min-h-screen px-4 py-4 md:px-6 lg:px-8">
      <div className="mx-auto flex max-w-7xl flex-col gap-6 pb-8">
        <header className="panel flex flex-col gap-5 px-6 py-6 md:flex-row md:items-center md:justify-between md:px-8">
          <div>
            <p className="text-xs uppercase tracking-[0.35em] text-vs-text-muted">Dashboard</p>
            <h1 className="mt-3 text-4xl font-medium tracking-tight md:text-5xl">
              {auth.user.display_name}, your trade operations surface.
            </h1>
            <p className="mt-3 text-sm text-vs-text-secondary">
              Backend {health?.status ?? 'unknown'} · Snapshot #{latestSnapshot?.snapshot_id ?? 'n/a'}
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            {auth.user.is_admin ? (
              <Link href="/admin" className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm">Admin</Link>
            ) : null}
            <Link href="/account" className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm">Account</Link>
            <form action={logoutAction}>
              <button className="rounded-md bg-vs-accent px-4 py-3 text-sm font-medium text-slate-950">Log out</button>
            </form>
          </div>
        </header>

        {!auth.user.onboarding_completed ? (
          <section className="panel flex flex-col gap-4 px-6 py-5 md:flex-row md:items-center md:justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Onboarding</p>
              <p className="mt-2 text-sm text-vs-text-secondary">
                Link a character, sync wallet and orders, then mark onboarding complete.
              </p>
            </div>
            <form action={completeOnboardingAction}>
              <button className="rounded-md bg-vs-highlight px-4 py-3 text-sm font-medium text-slate-950">Mark onboarding complete</button>
            </form>
          </section>
        ) : null}

        <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
          <div className="panel px-6 py-6 md:px-8">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Opportunity scan</p>
                <p className="mt-2 text-sm text-vs-text-secondary">Analytics, margins, and route history over the current snapshot.</p>
              </div>
              <div className="font-data text-2xl text-vs-highlight">{opportunities.total}</div>
            </div>

            <form className="mt-6 grid gap-3 md:grid-cols-3" action="/dashboard">
              <input name="item_name" defaultValue={filters.itemName} placeholder="Item" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input name="source_station_name" defaultValue={filters.sourceStation} placeholder="Source station" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input name="destination_station_name" defaultValue={filters.destinationStation} placeholder="Destination station" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input name="min_estimated_profit" defaultValue={filters.minProfit} placeholder="Min profit" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input name="min_margin_percent" defaultValue={filters.minMargin} placeholder="Min margin %" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input name="limit" defaultValue={filters.limit} placeholder="Limit" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <button className="rounded-md bg-vs-accent px-4 py-3 font-medium text-slate-950 md:col-span-3">Apply filters</button>
            </form>

            <div className="mt-6 grid gap-4 lg:grid-cols-2">
              {opportunities.items.slice(0, 6).map((item) => (
                <article key={item.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">{item.item_name}</p>
                      <p className="mt-2 text-sm text-vs-text-secondary">{item.source_station_name} → {item.destination_station_name}</p>
                    </div>
                    <div className="font-data text-xl text-vs-profit">{formatCompactIsk(item.estimated_profit)}</div>
                  </div>
                  <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                    <div>
                      <p className="text-vs-text-muted">Margin</p>
                      <p>{formatPercent(item.margin_percent)}</p>
                    </div>
                    <div>
                      <p className="text-vs-text-muted">Composite</p>
                      <p>{item.composite_score ?? 'n/a'}</p>
                    </div>
                    <div>
                      <p className="text-vs-text-muted">Trend</p>
                      <p>{item.trend_percent ? formatPercent(item.trend_percent) : 'n/a'}</p>
                    </div>
                    <div>
                      <p className="text-vs-text-muted">Volume</p>
                      <p>{item.available_volume.toLocaleString('en-US')}</p>
                    </div>
                  </div>
                  {item.ranking_explanation.length > 0 ? (
                    <ul className="mt-4 space-y-1 text-sm text-vs-text-secondary">
                      {item.ranking_explanation.slice(0, 2).map((note) => (
                        <li key={note}>{note}</li>
                      ))}
                    </ul>
                  ) : null}
                  <form action={addWatchlistItemAction} className="mt-4 flex gap-2">
                    <input type="hidden" name="watchlist_id" value={watchlists.items[0]?.id ?? ''} />
                    <input type="hidden" name="item_type_id" value={item.item_type_id} />
                    <input name="notes" placeholder="Notes for primary watchlist" className="min-w-0 flex-1 rounded-md border border-[color:var(--vs-border)] bg-black/10 px-3 py-2 text-sm" />
                    <button disabled={!watchlists.items[0]} className="rounded-md border border-[color:var(--vs-border-strong)] px-3 py-2 text-sm disabled:opacity-40">Track</button>
                  </form>
                </article>
              ))}
            </div>
          </div>

          <aside className="space-y-6">
            <section className="panel px-6 py-6">
              <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Route history</p>
              {history && history.items.length > 0 ? (
                <div className="mt-4 space-y-3 text-sm">
                  {history.items.slice(0, 5).map((entry) => (
                    <div key={`${entry.snapshot_id}-${entry.recorded_at}`} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-3">
                      <div className="flex items-center justify-between gap-3">
                        <span>Snapshot #{entry.snapshot_id}</span>
                        <span className="font-data text-vs-highlight">{formatCompactIsk(entry.estimated_profit)}</span>
                      </div>
                      <p className="mt-2 text-vs-text-secondary">Margin {formatPercent(entry.margin_percent)} · Volume {entry.available_volume.toLocaleString('en-US')}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-4 text-sm text-vs-text-secondary">Route history appears after multiple snapshots.</p>
              )}
            </section>

            <section className="panel px-6 py-6">
              <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Billing</p>
              <p className="mt-3 font-data text-2xl text-vs-highlight">{billing?.current_plan_label ?? 'Unknown plan'}</p>
              <p className="mt-2 text-sm text-vs-text-secondary">Status {billing?.subscription_status ?? 'unknown'}</p>
              <div className="mt-4 space-y-3">
                {billing?.plans.map((plan) => (
                  <form key={plan.code} action={startCheckoutAction} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                    <input type="hidden" name="plan_code" value={plan.code} />
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <p className="font-data text-lg text-vs-text-primary">{plan.label}</p>
                        <p className="text-sm text-vs-text-secondary">{plan.price_label}</p>
                      </div>
                      <button className="rounded-md border border-[color:var(--vs-border-strong)] px-3 py-2 text-sm">Choose</button>
                    </div>
                  </form>
                ))}
              </div>
            </section>
          </aside>
        </section>

        <section className="grid gap-6 lg:grid-cols-3">
          <section className="panel px-6 py-6">
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Watchlists</p>
              <span className="font-data text-vs-highlight">{watchlists.total}</span>
            </div>
            <form action={createWatchlistAction} className="mt-4 space-y-3">
              <input name="name" placeholder="New watchlist name" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input name="description" placeholder="Description" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <button className="w-full rounded-md bg-vs-accent px-4 py-3 font-medium text-slate-950">Create watchlist</button>
            </form>
            <div className="mt-5 space-y-3">
              {watchlists.items.map((watchlist) => (
                <div key={watchlist.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm text-vs-text-primary">{watchlist.name}</p>
                      <p className="text-xs text-vs-text-secondary">{watchlist.description ?? 'No description'}</p>
                    </div>
                    <form action={deleteWatchlistAction}>
                      <input type="hidden" name="watchlist_id" value={watchlist.id} />
                      <button className="text-xs text-vs-highlight">Delete</button>
                    </form>
                  </div>
                  <div className="mt-3 space-y-2 text-sm text-vs-text-secondary">
                    {watchlist.items.map((item) => (
                      <form key={item.id} action={removeWatchlistItemAction} className="flex items-center justify-between gap-3">
                        <input type="hidden" name="watchlist_id" value={watchlist.id} />
                        <input type="hidden" name="watchlist_item_id" value={item.id} />
                        <span>{item.item_name}</span>
                        <button className="text-xs text-vs-highlight">Remove</button>
                      </form>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="panel px-6 py-6">
            <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Filters and alerts</p>
            <form action={saveCurrentFilterAction} className="mt-4 space-y-3">
              <input name="name" placeholder="Save current filter as" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input type="hidden" name="item_name" value={filters.itemName} />
              <input type="hidden" name="source_station_name" value={filters.sourceStation} />
              <input type="hidden" name="destination_station_name" value={filters.destinationStation} />
              <input type="hidden" name="min_estimated_profit" value={filters.minProfit} />
              <input type="hidden" name="min_margin_percent" value={filters.minMargin} />
              <input type="hidden" name="limit" value={filters.limit} />
              <button className="w-full rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3">Save filter</button>
            </form>
            <form action={createAlertRuleFromFiltersAction} className="mt-4 space-y-3">
              <input name="name" placeholder="Alert rule name" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input type="hidden" name="min_estimated_profit" value={filters.minProfit} />
              <input type="hidden" name="min_margin_percent" value={filters.minMargin} />
              <button className="w-full rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3">Create rule from current filters</button>
            </form>
            <div className="mt-5 space-y-3">
              {savedFilters.items.map((filter) => (
                <div key={filter.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-center justify-between gap-3">
                    <Link href={buildSavedFilterHref(filter.filter_json)} className="text-sm text-vs-text-primary">{filter.name}</Link>
                    <form action={deleteSavedFilterAction}>
                      <input type="hidden" name="saved_filter_id" value={filter.id} />
                      <button className="text-xs text-vs-highlight">Delete</button>
                    </form>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-5 space-y-3">
              {alertRules.items.map((rule) => (
                <div key={rule.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm text-vs-text-primary">{rule.name}</p>
                      <p className="text-xs text-vs-text-secondary">{rule.last_evaluated_at ? formatTimestamp(rule.last_evaluated_at) : 'Never evaluated'}</p>
                    </div>
                    <div className="flex gap-2">
                      <form action={toggleAlertRuleAction}>
                        <input type="hidden" name="rule_id" value={rule.id} />
                        <input type="hidden" name="is_enabled" value={String(!rule.is_enabled)} />
                        <button className="text-xs text-vs-highlight">{rule.is_enabled ? 'Disable' : 'Enable'}</button>
                      </form>
                      <form action={deleteAlertRuleAction}>
                        <input type="hidden" name="rule_id" value={rule.id} />
                        <button className="text-xs text-vs-highlight">Delete</button>
                      </form>
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-5 flex gap-3">
              <form action={evaluateAlertsAction} className="flex-1">
                <button className="w-full rounded-md bg-vs-accent px-4 py-3 font-medium text-slate-950">Evaluate alerts</button>
              </form>
              <form action={markAllAlertsReadAction} className="flex-1">
                <button className="w-full rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3">Mark all read</button>
              </form>
            </div>
          </section>

          <section className="panel px-6 py-6">
            <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Characters and notifications</p>
            <div className="mt-4 flex flex-wrap gap-3">
              {ssoConnect ? (
                <a href={ssoConnect.authorize_url} className="rounded-md bg-vs-highlight px-4 py-3 text-sm font-medium text-slate-950">Link EVE character</a>
              ) : (
                <span className="rounded-md border border-[color:var(--vs-border)] px-4 py-3 text-sm text-vs-text-secondary">SSO not configured</span>
              )}
              <form action={syncWalletAction}><button disabled={!hasLinkedCharacter} className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm disabled:cursor-not-allowed disabled:opacity-40">Sync wallet</button></form>
              <form action={syncOrdersAction}><button disabled={!hasLinkedCharacter} className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm disabled:cursor-not-allowed disabled:opacity-40">Sync orders</button></form>
              <form action={syncAssetsAction}><button disabled={!hasLinkedCharacter} className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm disabled:cursor-not-allowed disabled:opacity-40">Sync assets</button></form>
            </div>
            {!hasLinkedCharacter ? (
              <p className="mt-3 text-sm text-vs-text-secondary">
                Link a character before running wallet, order, or asset sync.
              </p>
            ) : null}
            <div className="mt-4 rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4 text-sm text-vs-text-secondary">
              <p>Linked characters: {characterContext?.linked_characters ?? 0}</p>
              <p className="mt-2">Wallet balance: {characterContext ? formatIsk(characterContext.total_wallet_balance) : 'n/a'}</p>
              <p className="mt-2">Active orders: {characterContext?.active_order_count ?? 0}</p>
            </div>
            <div className="mt-4 space-y-3">
              {linkedCharacters.items.map((character) => (
                <div key={character.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm text-vs-text-primary">{character.character_name}</p>
                      <p className="text-xs text-vs-text-secondary">{character.corporation_name ?? 'Independent pilot'}</p>
                    </div>
                    <form action={unlinkCharacterAction}>
                      <input type="hidden" name="linked_character_id" value={character.id} />
                      <button className="text-xs text-vs-highlight">Unlink</button>
                    </form>
                  </div>
                </div>
              ))}
            </div>
            <form action={updateNotificationPreferencesAction} className="mt-5 space-y-3 rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
              <input type="hidden" name="in_app_enabled" value={String(!notificationPreferences.in_app_enabled)} />
              <input type="hidden" name="email_enabled" value={String(notificationPreferences.email_enabled)} />
              <input type="hidden" name="webhook_enabled" value={String(notificationPreferences.webhook_enabled)} />
              <p className="text-sm text-vs-text-secondary">In-app delivery is currently {notificationPreferences.in_app_enabled ? 'enabled' : 'disabled'}.</p>
              <button className="w-full rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm">Toggle in-app delivery</button>
            </form>
            <form action={createNotificationChannelAction} className="mt-4 grid gap-3">
              <select name="channel_type" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3">
                <option value="email">Email</option>
                <option value="webhook">Webhook</option>
              </select>
              <input name="destination" placeholder="Destination" className="rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <button className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3">Add delivery channel</button>
            </form>
            <div className="mt-4 space-y-3">
              {notificationChannels.items.map((channel) => (
                <div key={channel.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-center justify-between gap-3 text-sm">
                    <div>
                      <p className="text-vs-text-primary">{channel.channel_type}</p>
                      <p className="text-vs-text-secondary">{channel.destination}</p>
                    </div>
                    <form action={deleteNotificationChannelAction}>
                      <input type="hidden" name="channel_id" value={channel.id} />
                      <button className="text-xs text-vs-highlight">Delete</button>
                    </form>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-5 flex gap-3">
              <form action={processNotificationsAction} className="flex-1">
                <button className="w-full rounded-md bg-vs-accent px-4 py-3 font-medium text-slate-950">Process notifications</button>
              </form>
            </div>
            <div className="mt-4 space-y-3 text-sm">
              {alerts.items.slice(0, 4).map((alert) => (
                <div key={alert.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-vs-text-primary">{alert.item_name}</p>
                      <p className="text-vs-text-secondary">{formatCompactIsk(alert.payload_json.estimated_profit)} · {alert.payload_json.source_station_name} → {alert.payload_json.destination_station_name}</p>
                    </div>
                    {!alert.is_read ? (
                      <form action={markAlertReadAction}>
                        <input type="hidden" name="alert_id" value={alert.id} />
                        <button className="text-xs text-vs-highlight">Mark read</button>
                      </form>
                    ) : null}
                  </div>
                </div>
              ))}
              {notificationDeliveries.items.slice(0, 3).map((delivery) => (
                <div key={delivery.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-3 text-vs-text-secondary">
                  Delivery {delivery.channel_type} · {delivery.status} · {formatTimestamp(delivery.created_at)}
                </div>
              ))}
            </div>
          </section>
        </section>
      </div>
    </main>
  );
}
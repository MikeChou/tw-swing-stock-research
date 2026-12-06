-- Append-only, bitemporal evidence for issuer and industry classifications.
-- Snapshot observation dates are NOT treated as historical effective dates.
create table if not exists public.stock_master_history (
  history_id text primary key,
  market text not null check (market in ('TWSE','TPEx')),
  symbol text not null,
  company_name text,
  short_name text,
  instrument_type text not null,
  listing_status text not null,
  listing_date date,
  delisting_date date,
  industry_code text,
  industry_name text,
  industry_dictionary_version text,
  valid_from date,
  valid_to date,
  effective_date_basis text not null check (
    effective_date_basis in ('official_effective_date','listing_date','delisting_date','observation_only')
  ),
  source_report_date date,
  observed_at timestamptz not null,
  source_endpoint text not null,
  source_payload_sha256 text not null,
  raw_payload jsonb not null,
  created_at timestamptz not null default now(),
  check (valid_to is null or valid_from is null or valid_to > valid_from),
  check (
    (effective_date_basis = 'observation_only' and valid_from is null and valid_to is null)
    or
    (effective_date_basis <> 'observation_only' and valid_from is not null)
  )
);
create index if not exists idx_stock_master_history_pit
  on public.stock_master_history(market, symbol, valid_from, valid_to);
create index if not exists idx_stock_master_history_observed
  on public.stock_master_history(observed_at desc);
create index if not exists idx_stock_master_history_industry
  on public.stock_master_history(market, industry_code, valid_from);

create or replace function public.reject_stock_master_history_mutation()
returns trigger language plpgsql as $$
begin
  raise exception 'stock_master_history is append-only; insert a new evidence version';
end;
$$;
drop trigger if exists trg_stock_master_history_immutable on public.stock_master_history;
create trigger trg_stock_master_history_immutable
before update or delete on public.stock_master_history
for each row execute function public.reject_stock_master_history_mutation();

alter table public.stock_master_history enable row level security;
comment on table public.stock_master_history is
'Append-only bitemporal issuer/industry evidence. observation_only rows must never be used for point-in-time historical membership.';

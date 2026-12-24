alter table orders add column guest text;
alter table orders alter column name drop not null;

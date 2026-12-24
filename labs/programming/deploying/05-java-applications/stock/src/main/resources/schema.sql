create table if not exists stock (name text primary key, kg int not null);
insert into stock values ('beans', 42), ('sugar', 7) on conflict do nothing;

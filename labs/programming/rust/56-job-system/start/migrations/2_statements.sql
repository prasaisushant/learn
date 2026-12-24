CREATE TABLE statements (
    cafe  int  NOT NULL,
    month text NOT NULL,
    made  timestamptz NOT NULL DEFAULT now()
);

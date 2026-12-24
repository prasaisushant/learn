CREATE TABLE customers (
    id     int  PRIMARY KEY,
    points int  NOT NULL CHECK (points >= 0)
);

CREATE TABLE transfers (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    key      text NOT NULL UNIQUE,
    sender   int  NOT NULL REFERENCES customers,
    receiver int  NOT NULL REFERENCES customers,
    points   int  NOT NULL CHECK (points > 0),
    CHECK (sender <> receiver)
);

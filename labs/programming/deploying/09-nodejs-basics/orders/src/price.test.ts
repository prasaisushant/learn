import assert from "node:assert";
import { test } from "node:test";
import { price } from "./price.ts";

test("one cup", () => assert.equal(price({ item: "coffee", cups: 1 }), 3.5));
test("the tenth cup is free", () => assert.equal(price({ item: "coffee", cups: 10 }), 31.5));

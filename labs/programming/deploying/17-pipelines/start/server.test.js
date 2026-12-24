process.env.CURRENCY = 'EUR';
const test = require('node:test');
const assert = require('node:assert');
const { total } = require('./server.js');

test('one coffee', () => assert.equal(total({ coffee: '1' }), 350));
test('two coffees and one tea', () => assert.equal(total({ coffee: '2', tea: '1' }), 950));

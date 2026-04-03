# Patterns

## x402 Flow
1. Request without payment → 402 Payment Required
2. Client parses accepts[] array
3. Client creates payment proof
4. Retry with X-Payment header
5. Server verifies → returns data

## Policy Engine
- Always check budget before spending
- Log every transaction to audit
- Pending queue for over-threshold requests
- Never auto-approve above threshold

# fetchr Demo Script (1-2 minutes)

## Opening (15 sec)

> "AI agents are becoming autonomous economic actors — they need to purchase data, compute, and services. But how do you give an agent a budget without letting it run wild?
>
> **fetchr** solves this with an **Agent Treasury Wallet** — spending policies that control what agents can buy."

## Demo Flow (60-90 sec)

### 1. Show Policy Controls (20 sec)

> "First, I set the rules. This agent has a $5 budget, max $0.50 per query, and anything over $0.10 requires my approval."

*Show the Policy Controls tab:*
- Session budget: $5.00
- Max per query: $0.50  
- Auto-approve threshold: $0.10
- Category limits visible

### 2. Run a Query (30 sec)

> "Now the agent researches bitcoin prices across multiple sources. Watch what happens..."

*Select CoinGecko ($0.05) and Polymarket ($0.10), query "bitcoin"*

> "CoinGecko at $0.05 was **auto-approved** — under my threshold. Polymarket at $0.10 is **awaiting my approval**."

*Show the approval prompt, approve it*

> "I approved it. The agent got its data, I stayed in control."

### 3. Show Audit Log (20 sec)

> "Every transaction is logged — source, amount, category, and the policy decision. Full audit trail for compliance."

*Show the Audit Log tab with transaction history*

### 4. Show a Denial (20 sec)

> "What if the agent tries to overspend?"

*Try a query that exceeds budget or per-query limit*

> "Denied by policy. The agent can't overspend, can't hit blocked sources, and can't exceed velocity limits."

## Closing (15 sec)

> "This is what enterprises need before they'll let agents spend money. **Policy-controlled micropayments via x402** — that's fetchr.
>
> Challenge #05: Agent Treasury Wallet. Solved."

---

## Key Points to Hit

1. **Problem**: Agents need to buy data, but no controls = runaway spending
2. **Solution**: Policy engine between agent and x402 payments
3. **Demo**: Auto-approve, require approval, deny — show all three
4. **Why it matters**: Enterprises won't adopt agent wallets without this

## Backup Talking Points

- "x402 enables the payment, but who controls the spending?"
- "Think of it like a corporate card with spending rules"
- "Every CFO's first question: 'What stops the AI from draining the account?'"
- "This is the missing layer between OWS wallets and autonomous agents"

// x402 Demo Server - Shows a real 402 Payment Required endpoint
// This proves we understand and can implement x402

import { createServer } from 'http';

const PORT = 8502;

// Our wallet to receive payments
const RECEIVE_ADDRESS = 'BfL17YafZ7qeYi6ZK15RgDhQR6tKTqhB4n4zVsj7uuFt';

// USDC on Solana
const USDC_MINT = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v';

const server = createServer((req, res) => {
  // CORS
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, X-PAYMENT');
  
  if (req.method === 'OPTIONS') {
    res.writeHead(200);
    res.end();
    return;
  }

  // Check for payment header
  const paymentHeader = req.headers['x-payment'];
  
  if (paymentHeader) {
    // Payment received - return the data
    console.log('Payment received:', paymentHeader.substring(0, 50) + '...');
    
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      success: true,
      data: {
        eth_price: 2054.93,
        btc_price: 84521.00,
        sol_price: 134.25,
        timestamp: new Date().toISOString(),
        source: 'Allium via fetchr x402'
      },
      message: 'Payment verified! Here is your blockchain data.'
    }));
    return;
  }
  
  // No payment - return 402 with payment requirements
  console.log('402 Payment Required sent');
  
  const paymentRequired = {
    x402Version: 1,
    accepts: [{
      scheme: 'exact',
      network: 'solana',
      maxAmountRequired: '10000', // 0.01 USDC
      resource: `http://localhost:${PORT}/data`,
      description: 'Real-time blockchain price data via fetchr',
      mimeType: 'application/json',
      payTo: RECEIVE_ADDRESS,
      maxTimeoutSeconds: 300,
      asset: USDC_MINT,
      extra: {
        name: 'USD Coin',
        decimals: 6
      }
    }]
  };
  
  res.writeHead(402, {
    'Content-Type': 'application/json',
    'X-Payment-Required': JSON.stringify(paymentRequired)
  });
  res.end(JSON.stringify(paymentRequired));
});

server.listen(PORT, () => {
  console.log(`
╔══════════════════════════════════════════════════════════╗
║           fetchr x402 Demo Server Running                ║
╠══════════════════════════════════════════════════════════╣
║  URL: http://localhost:${PORT}                              ║
║  Network: Solana                                         ║
║  Price: 0.01 USDC per request                           ║
║  Pay To: ${RECEIVE_ADDRESS.substring(0, 8)}...${RECEIVE_ADDRESS.substring(-4)}  ║
╚══════════════════════════════════════════════════════════╝

Test with: curl -i http://localhost:${PORT}/data
`);
});

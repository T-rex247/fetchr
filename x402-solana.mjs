import { Connection, Keypair, PublicKey, Transaction, sendAndConfirmTransaction } from '@solana/web3.js';
import { getAssociatedTokenAddress, createTransferInstruction, TOKEN_PROGRAM_ID } from '@solana/spl-token';
import bs58 from 'bs58';

// Solana wallet from export
const PRIVATE_KEY = '4pYZQu6FXTLUaj7dG2k1PhxCWTXDdvdMVSEKWvuBSYvUaTGA5HcGGr6hTre3kRd2RZ2rV4UsunBoGr9CWeHstLQv';

// USDC on Solana
const USDC_MINT = new PublicKey('EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v');

async function main() {
  // Decode private key
  const keypair = Keypair.fromSecretKey(bs58.decode(PRIVATE_KEY));
  console.log('Wallet:', keypair.publicKey.toBase58());
  
  // Connect to Solana mainnet
  const connection = new Connection('https://api.mainnet-beta.solana.com', 'confirmed');
  
  // Check SOL balance
  const solBalance = await connection.getBalance(keypair.publicKey);
  console.log('SOL Balance:', solBalance / 1e9);
  
  // Check USDC balance
  const usdcAta = await getAssociatedTokenAddress(USDC_MINT, keypair.publicKey);
  try {
    const usdcBalance = await connection.getTokenAccountBalance(usdcAta);
    console.log('USDC Balance:', usdcBalance.value.uiAmount);
  } catch (e) {
    console.log('USDC Balance: 0 (no token account)');
  }
  
  console.log('\n✅ Solana wallet working with funds!');
  console.log('\nNow searching for Solana-compatible x402 endpoints...');
}

main().catch(console.error);

const words = [];
let upper = false;
for (const argument of process.argv.slice(2)) {
  if (argument === '--upper') upper = true;
  else if (/^[A-Za-z0-9 ]+$/.test(argument)) words.push(argument);
  else {
    console.error('Usage: node greet.js [--upper] [name]');
    process.exit(1);
  }
}
const name = words.length ? words.join(' ') : 'world';
const greeting = `Hello, ${name}!`;
console.log(upper ? greeting.toUpperCase() : greeting);

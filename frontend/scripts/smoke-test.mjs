const baseUrl = process.env.FRONTEND_SMOKE_BASE_URL ?? 'http://127.0.0.1:3000';
const attempts = Number(process.env.FRONTEND_SMOKE_ATTEMPTS ?? '12');
const delayMs = Number(process.env.FRONTEND_SMOKE_DELAY_MS ?? '1000');

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchText(path) {
  const response = await fetch(`${baseUrl}${path}`, { cache: 'no-store' });

  if (!response.ok) {
    throw new Error(
      `Request failed for ${path}: ${response.status} ${response.statusText}`
    );
  }

  return response.text();
}

function assertIncludes(html, expected, label) {
  if (!html.includes(expected)) {
    throw new Error(`Missing expected text for ${label}: ${expected}`);
  }
}

async function runChecks() {
  const landingHtml = await fetchText('/');
  assertIncludes(landingHtml, 'Build EVE trade workflows around signal', 'landing headline');
  assertIncludes(landingHtml, 'Signals', 'signals feature');
  assertIncludes(landingHtml, 'Plans', 'plans section');

  const loginHtml = await fetchText('/login');
  assertIncludes(loginHtml, 'Continue into the trade console.', 'login heading');
  assertIncludes(loginHtml, 'Log in', 'login action');

  const registerHtml = await fetchText('/register');
  assertIncludes(registerHtml, 'Create a pilot workspace.', 'register heading');
  assertIncludes(registerHtml, 'Create account', 'register action');
}

let lastError;
for (let attempt = 1; attempt <= attempts; attempt += 1) {
  try {
    await runChecks();
    console.log(`FRONTEND_SMOKE_OK attempt=${attempt}`);
    process.exit(0);
  } catch (error) {
    lastError = error;
    if (attempt < attempts) {
      await sleep(delayMs);
    }
  }
}

console.error(
  'FRONTEND_SMOKE_FAILED',
  lastError instanceof Error ? lastError.message : String(lastError)
);
process.exit(1);

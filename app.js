// Global State
let currentData = null;
let expandedConvId = null;
let refreshTimer = null;
let dailyChartInstance = null;
let modelChartInstance = null;
let currentCurrency = 'CNY'; // 'CNY' or 'USD'
let currentChartMode = 'tokens'; // 'tokens' or 'cost'
let currentTimeRange = '7d'; // '7d', '30d', 'all'
let currentPlatform = 'all'; // 'all', 'antigravity', 'chatgpt'
let selectedDayFilter = null; // 'YYYY-MM-DD' or null

// Official Verified Pricing Catalog (USD / 1M Tokens)
const PRICING_CATALOG = {
  // Google Gemini (ai.google.dev/pricing)
  'gemini-4-argon': { input: 4.00, cached: 0.20, output: 20.00 },
  'gemini-4-carbon': { input: 4.00, cached: 0.20, output: 20.00 },
  'gemini-4-hydrogen': { input: 1.50, cached: 0.075, output: 7.50 },
  'gemini-4-neon': { input: 3.00, cached: 0.15, output: 15.00 },
  'gemini-helium': { input: 1.50, cached: 0.075, output: 7.50 },
  'gemini-3.8-flash': { input: 0.75, cached: 0.075, output: 3.75 },
  'gemini-3.7-flash': { input: 0.75, cached: 0.075, output: 3.75 },
  'gemini-3.6-flash': { input: 0.75, cached: 0.075, output: 3.75 },
  'gemini-flash': { input: 0.10, cached: 0.025, output: 0.40 },
  'gemini-pro': { input: 1.25, cached: 0.3125, output: 5.00 },
  'gemini-2.5-pro': { input: 1.25, cached: 0.125, output: 10.00 },
  'gemini-2.5-flash': { input: 0.30, cached: 0.03, output: 2.50 },
  
  // Anthropic Claude (anthropic.com/pricing)
  'claude-fable-5-2': { input: 8.00, cached: 0.20, output: 40.00 },
  'claude-fable-5-1': { input: 10.00, cached: 0.25, output: 50.00 },
  'claude-fable-5': { input: 10.00, cached: 1.00, output: 50.00 },
  'claude-opus-5-6': { input: 4.00, cached: 0.20, output: 20.00 },
  'claude-opus-5-5': { input: 4.00, cached: 0.20, output: 20.00 },
  'claude-opus-5.5': { input: 4.00, cached: 0.20, output: 20.00 },
  'opus-5.5': { input: 4.00, cached: 0.20, output: 20.00 },
  'claude-sonnet-5-5': { input: 2.00, cached: 0.10, output: 10.00 },
  'claude-sonnet-5.5': { input: 2.00, cached: 0.10, output: 10.00 },
  'sonnet-5.5': { input: 2.00, cached: 0.10, output: 10.00 },
  'claude-haiku-5-5': { input: 0.10, cached: 0.01, output: 0.50 },
  'claude-sonnet': { input: 3.00, cached: 0.30, output: 15.00 },
  'claude-opus': { input: 5.00, cached: 0.50, output: 25.00 },
  'claude-haiku': { input: 1.00, cached: 0.10, output: 5.00 },

  // OpenAI Official API (openai.com/api/pricing)
  'gpt-6.3-astra': { input: 8.00, cached: 0.40, output: 40.00 },
  'gpt-6.2-sol': { input: 2.00, cached: 0.10, output: 10.00 },
  'gpt-6.2-astra': { input: 8.00, cached: 0.40, output: 40.00 },
  'gpt-6.1-sol': { input: 2.00, cached: 0.10, output: 10.00 },
  'gpt-6.1-terra': { input: 1.00, cached: 0.05, output: 5.00 },
  '6.1sol': { input: 2.00, cached: 0.10, output: 10.00 },
  '6.1-sol': { input: 2.00, cached: 0.10, output: 10.00 },
  'gpt-6.1': { input: 2.00, cached: 0.10, output: 10.00 },
  'gpt-6-astra': { input: 10.00, cached: 1.00, output: 50.00 },
  'gpt-6-luna': { input: 0.10, cached: 0.01, output: 0.50 },
  'gpt-5.6-sol': { input: 5.00, cached: 0.50, output: 30.00 },
  'gpt-5.6-terra': { input: 2.00, cached: 0.20, output: 12.00 },
  'gpt-5.6-luna': { input: 0.20, cached: 0.02, output: 1.20 },
  'gpt-5.6': { input: 5.00, cached: 0.50, output: 30.00 },
  'gpt-5.5': { input: 5.00, cached: 0.50, output: 30.00 },
  'gpt-5-codex': { input: 1.25, cached: 0.125, output: 10.00 },
  'gpt-5.1-codex': { input: 1.25, cached: 0.125, output: 10.00 },
  'gpt-5.3-codex': { input: 1.75, cached: 0.175, output: 14.00 },
  'gpt-5-mini': { input: 0.25, cached: 0.025, output: 2.00 },
  'o3': { input: 2.00, cached: 0.50, output: 8.00 },
  'o3-mini': { input: 1.10, cached: 0.275, output: 4.40 },
  'o4-mini': { input: 1.10, cached: 0.275, output: 4.40 },
  'o1': { input: 15.00, cached: 7.50, output: 60.00 },
  'gpt-4.1': { input: 2.00, cached: 0.50, output: 8.00 },
  'gpt-4.1-mini': { input: 0.40, cached: 0.10, output: 1.60 },

  'default': { input: 1.00, cached: 0.10, output: 4.00 }
};

function formatRate(val) {
  if (val === null || val === undefined) return '0';
  const n = Number(val);
  return n % 1 === 0 ? n.toString() : n.toString();
}

function getModelRates(modelName) {
  const m = (modelName || '').toLowerCase().trim();
  if (PRICING_CATALOG[m]) return PRICING_CATALOG[m];
  if (m.includes('gpt-6.3') && m.includes('astra')) return PRICING_CATALOG['gpt-6.3-astra'];
  if (m.includes('gpt-6.2') && m.includes('astra')) return PRICING_CATALOG['gpt-6.2-astra'];
  if (m.includes('gpt-6.2') && m.includes('sol')) return PRICING_CATALOG['gpt-6.2-sol'];
  if (m.includes('6.1') && m.includes('terra')) return PRICING_CATALOG['gpt-6.1-terra'];
  if (m === 'gpt-6.1-sol' || (m.includes('6.1') && m.includes('sol')) || m === '6.1sol' || m === '6.1-sol' || m.includes('gpt-6.1')) return PRICING_CATALOG['gpt-6.1-sol'];
  if (m.includes('gpt-6') && m.includes('astra')) return PRICING_CATALOG['gpt-6-astra'];
  if (m.includes('gpt-6') && m.includes('luna')) return PRICING_CATALOG['gpt-6-luna'];
  if (m.includes('gpt-6') || m.startsWith('gpt-6')) return PRICING_CATALOG['gpt-6.1-sol'];
  if (m === 'gpt-5.6-sol' || (m.includes('gpt-5.6') && m.includes('sol'))) return PRICING_CATALOG['gpt-5.6-sol'];
  if (m === 'gpt-5.6-luna' || (m.includes('gpt-5.6') && m.includes('luna'))) return PRICING_CATALOG['gpt-5.6-luna'];
  if (m === 'gpt-5.6-terra' || (m.includes('gpt-5.6') && m.includes('terra'))) return PRICING_CATALOG['gpt-5.6-terra'];
  if (m === 'gpt-5.6' || m.startsWith('gpt-5.6')) return PRICING_CATALOG['gpt-5.6-sol'];
  if (m === 'gpt-5.5') return PRICING_CATALOG['gpt-5.5'];
  if (m.includes('gpt-5.3')) return PRICING_CATALOG['gpt-5.3-codex'];
  if (m.includes('gpt-5.1')) return PRICING_CATALOG['gpt-5.1-codex'];
  if (m.includes('gemini') && m.includes('argon')) return PRICING_CATALOG['gemini-4-argon'];
  if (m.includes('gemini') && m.includes('carbon')) return PRICING_CATALOG['gemini-4-carbon'];
  if (m.includes('gemini') && m.includes('hydrogen')) return PRICING_CATALOG['gemini-4-hydrogen'];
  if (m.includes('gemini') && m.includes('neon')) return PRICING_CATALOG['gemini-4-neon'];
  if (m.includes('gemini') && m.includes('helium')) return PRICING_CATALOG['gemini-helium'];
  if (m.includes('gemini') && m.includes('3.8')) return PRICING_CATALOG['gemini-3.8-flash'];
  if (m.includes('gemini') && m.includes('3.7')) return PRICING_CATALOG['gemini-3.7-flash'];
  if (m.includes('gemini') && m.includes('3.6')) return PRICING_CATALOG['gemini-3.6-flash'];
  if (m.includes('gemini') && m.includes('pro')) return PRICING_CATALOG['gemini-pro'];
  if (m.includes('gemini')) return PRICING_CATALOG['gemini-3.7-flash'];
  if ((m.includes('fable') || m.includes('mythos')) && (m.includes('5.2') || m.includes('5-2') || m.includes('5_2'))) return PRICING_CATALOG['claude-fable-5-2'];
  if ((m.includes('fable') || m.includes('mythos')) && (m.includes('5.1') || m.includes('5-1') || m.includes('5_1'))) return PRICING_CATALOG['claude-fable-5-1'];
  if (m.includes('fable') || m.includes('mythos')) return PRICING_CATALOG['claude-fable-5'];
  if (m.includes('opus') && (m.includes('5.6') || m.includes('5-6') || m.includes('5_6'))) return PRICING_CATALOG['claude-opus-5-6'];
  if (m.includes('opus') && (m.includes('5.5') || m.includes('5-5') || m.includes('5_5'))) return PRICING_CATALOG['claude-opus-5-5'];
  if (m.includes('sonnet') && (m.includes('5.5') || m.includes('5-5') || m.includes('5_5'))) return PRICING_CATALOG['claude-sonnet-5-5'];
  if (m.includes('haiku') && (m.includes('5.5') || m.includes('5-5') || m.includes('5_5'))) return PRICING_CATALOG['claude-haiku-5-5'];
  if (m.includes('claude') && m.includes('haiku')) return PRICING_CATALOG['claude-haiku'];
  if (m.includes('claude') && m.includes('opus')) return PRICING_CATALOG['claude-opus'];
  if (m.includes('claude')) return PRICING_CATALOG['claude-sonnet'];
  if (m.includes('gpt-5') && m.includes('mini')) return PRICING_CATALOG['gpt-5-mini'];
  if (m.includes('gpt-5')) return PRICING_CATALOG['gpt-5-codex'];
  if (m.includes('gpt-4')) return PRICING_CATALOG['gpt-4.1'];
  if (m.includes('o3') && m.includes('mini')) return PRICING_CATALOG['o3-mini'];
  if (m.includes('o3')) return PRICING_CATALOG['o3'];
  if (m.includes('o4')) return PRICING_CATALOG['o4-mini'];
  if (m.includes('o1')) return PRICING_CATALOG['o1'];
  return PRICING_CATALOG['default'];
}

function calculateCost(inputTokens, cachedTokens, outputTokens, modelName, usdToCny = 7.25) {
  const rates = getModelRates(modelName);
  const inputCost = (inputTokens / 1000000.0) * rates.input;
  const cachedCost = (cachedTokens / 1000000.0) * rates.cached;
  const outputCost = (outputTokens / 1000000.0) * rates.output;
  const totalCost = inputCost + cachedCost + outputCost;
  const totalCostCny = totalCost * usdToCny;
  const noCacheCost = (((inputTokens + cachedTokens) / 1000000.0) * rates.input) + outputCost;
  const savings = Math.max(0, noCacheCost - totalCost);
  const savingsCny = savings * usdToCny;

  return { rates, inputCost, cachedCost, outputCost, totalCost, totalCostCny, savings, savingsCny };
}

// Helpers
function formatNumber(num) {
  if (num === null || num === undefined) return '0';
  return Number(num).toLocaleString();
}

function formatCompact(num) {
  if (!num) return '0';
  const n = Number(num);
  if (n >= 100000000) {
    return (n / 100000000).toFixed(2) + ' 亿';
  }
  if (n >= 1000000) {
    return (n / 1000000).toFixed(2) + ' M';
  }
  if (n >= 10000) {
    return (n / 10000).toFixed(1) + ' 万';
  }
  if (n >= 1000) {
    return (n / 1000).toFixed(1) + ' K';
  }
  return n.toLocaleString();
}

// Axis ticks: one unit system (万/亿) and no trailing zeros, e.g. 5000万, 1.5亿
function formatAxisTokens(num) {
  const n = Number(num) || 0;
  const trim = (v) => String(Number(v.toFixed(1)));
  if (n >= 100000000) return trim(n / 100000000) + '亿';
  if (n >= 10000) return trim(n / 10000) + '万';
  return String(n);
}

function formatMoney(amountUsd, amountCny = null, decimals = 2) {
  if (amountUsd === null || amountUsd === undefined || isNaN(amountUsd)) {
    return currentCurrency === 'CNY' ? '¥0.00' : '$0.00';
  }
  const rate = (currentData && currentData.usd_to_cny) ? currentData.usd_to_cny : 7.25;
  const cny = (amountCny !== null && amountCny !== undefined && !isNaN(amountCny) && amountCny > 0) 
    ? amountCny 
    : (amountUsd * rate);

  if (currentCurrency === 'CNY') {
    if (cny < 0.01 && cny > 0) {
      return `¥${cny.toFixed(4)}`;
    }
    return `¥${cny.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
  } else {
    if (amountUsd < 0.01 && amountUsd > 0) {
      return `$${amountUsd.toFixed(4)}`;
    }
    return `$${amountUsd.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
  }
}

function getModelTagClass(modelName) {
  const m = (modelName || '').toLowerCase();
  if (m.includes('gemini')) return 'model-gemini';
  if (m.includes('claude')) return 'model-claude';
  if (m.includes('gpt') || m.includes('codex') || m.includes('o3') || m.includes('o1') || m.includes('o4')) return 'model-gpt';
  return '';
}

const PLATFORM_NAMES = { antigravity: 'Antigravity', chatgpt: 'ChatGPT / Codex', claude: 'Claude Code' };

function getPlatformBadge(platform, withLabel = false) {
  const p = PLATFORM_NAMES[platform] ? platform : 'antigravity';
  const label = withLabel ? PLATFORM_NAMES[p] : '';
  return `<span class="tag platform-${p}${withLabel ? ' platform-label' : ''}" title="${PLATFORM_NAMES[p]}"><i class="pdot"></i>${label}</span>`;
}

// Read a design token from the active theme (charts are canvas, so they can't use CSS vars directly)
function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function withAlpha(hex, alpha) {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}

function chartTheme() {
  return {
    text: cssVar('--text-muted'),
    textStrong: cssVar('--text-primary'),
    grid: cssVar('--border-subtle'),
    surface: cssVar('--bg-secondary'),
    border: cssVar('--border-strong'),
    cached: cssVar('--series-cached'),
    input: cssVar('--series-input'),
    output: cssVar('--series-output'),
    money: cssVar('--money')
  };
}

function chartTooltipStyle(t) {
  return {
    backgroundColor: t.surface,
    borderColor: t.border,
    borderWidth: 1,
    titleColor: t.textStrong,
    bodyColor: t.textStrong,
    footerColor: t.text,
    titleFont: { family: 'Plus Jakarta Sans', size: 12, weight: '600' },
    bodyFont: { family: 'Plus Jakarta Sans', size: 11.5 },
    footerFont: { family: 'Plus Jakarta Sans', size: 11, weight: '400' },
    padding: 10,
    cornerRadius: 8,
    boxPadding: 4,
    usePointStyle: true
  };
}

// Stable per-render model colors, shared by the donut, its legend and the model cards
const MODEL_PALETTE = ['#8b93ff', '#2fb5a0', '#e07a52', '#6aa5ff', '#f0b44c', '#b48cf2', '#e46c8f', '#7cc4d8'];
let modelColorMap = {};

function modelCost(m) {
  return currentCurrency === 'CNY' ? m.total_cost_cny : m.total_cost_usd;
}

function sortModelsByCost(models) {
  return [...(models || [])].sort((a, b) => (modelCost(b) || 0) - (modelCost(a) || 0));
}

// Client-side cost enrichment
function enrichCostData(data) {
  const rate = data.usd_to_cny || 7.25;
  let grandTotalUsd = 0;
  let grandInputCostUsd = 0;
  let grandCachedCostUsd = 0;
  let grandOutputCostUsd = 0;
  let grandSavingsUsd = 0;

  // Process Models
  if (data.models) {
    data.models.forEach(m => {
      const c = calculateCost(m.input_tokens || 0, m.cached_tokens || 0, m.output_tokens || 0, m.name, rate);
      m.input_cost_usd = c.inputCost;
      m.cached_cost_usd = c.cachedCost;
      m.output_cost_usd = c.outputCost;
      m.total_cost_usd = (m.total_cost_usd && m.total_cost_usd > 0) ? m.total_cost_usd : c.totalCost;
      m.total_cost_cny = m.total_cost_usd * rate;
      m.savings_usd = c.savings;
      m.pricing_rates = m.pricing_rates || c.rates;

      grandTotalUsd += m.total_cost_usd;
      grandInputCostUsd += c.inputCost;
      grandCachedCostUsd += c.cachedCost;
      grandOutputCostUsd += c.outputCost;
      grandSavingsUsd += c.savings;
    });
  }

  // Process Conversations & Requests
  if (data.conversations) {
    data.conversations.forEach(conv => {
      let convTotalUsd = conv.total_cost_usd || 0;
      let convInputUsd = 0;
      let convCachedUsd = 0;
      let convOutputUsd = 0;
      let convSavingsUsd = 0;

      if (conv.requests && conv.requests.length > 0) {
        conv.requests.forEach(req => {
          const c = calculateCost(req.input_tokens || 0, req.cached_tokens || 0, req.output_tokens || 0, req.model, rate);
          req.input_cost_usd = c.inputCost;
          req.cached_cost_usd = c.cachedCost;
          req.output_cost_usd = c.outputCost;
          req.total_cost_usd = (req.total_cost_usd && req.total_cost_usd > 0) ? req.total_cost_usd : c.totalCost;
          req.total_cost_cny = req.total_cost_usd * rate;
          req.savings_usd = c.savings;
          req.pricing_rates = req.pricing_rates || c.rates;

          convInputUsd += c.inputCost;
          convCachedUsd += c.cachedCost;
          convOutputUsd += c.outputCost;
          convSavingsUsd += c.savings;
        });
        if (convTotalUsd === 0) {
          convTotalUsd = conv.requests.reduce((sum, r) => sum + r.total_cost_usd, 0);
        }
      } else {
        const primaryModel = (conv.models && conv.models.length > 0) ? conv.models[0] : 'default';
        const c = calculateCost(conv.input_tokens || 0, conv.cached_tokens || 0, conv.output_tokens || 0, primaryModel, rate);
        convTotalUsd = c.totalCost;
        convInputUsd = c.inputCost;
        convCachedUsd = c.cachedCost;
        convOutputUsd = c.outputCost;
        convSavingsUsd = c.savings;
      }

      conv.input_cost_usd = convInputUsd;
      conv.cached_cost_usd = convCachedUsd;
      conv.output_cost_usd = convOutputUsd;
      conv.total_cost_usd = convTotalUsd;
      conv.total_cost_cny = convTotalUsd * rate;
      conv.savings_usd = convSavingsUsd;
    });
  }

  // Process Daily
  if (data.daily) {
    data.daily.forEach(d => {
      const c = calculateCost(d.input_tokens || 0, d.cached_tokens || 0, d.output_tokens || 0, 'gemini-3.7-flash', rate);
      if (!d.total_cost_usd || d.total_cost_usd === 0) {
        d.total_cost_usd = c.totalCost;
      }
      d.total_cost_cny = d.total_cost_usd * rate;
    });
  }

  // Summary Update
  if (!data.summary) data.summary = {};
  data.summary.total_cost_usd = grandTotalUsd;
  data.summary.total_cost_cny = grandTotalUsd * rate;
  data.summary.input_cost_usd = grandInputCostUsd;
  data.summary.cached_cost_usd = grandCachedCostUsd;
  data.summary.output_cost_usd = grandOutputCostUsd;
  data.summary.savings_usd = grandSavingsUsd;
  data.summary.savings_cny = grandSavingsUsd * rate;
  data.usd_to_cny = rate;

  return data;
}

// Generate continuous N days ending on Today (默认 7 天 / 30 天)
function getRecentDaysSeries(dailyData, daysCount = 7) {
  const dailyMap = {};
  (dailyData || []).forEach(d => {
    dailyMap[d.date] = d;
  });

  const series = [];
  const today = new Date();
  
  for (let i = daysCount - 1; i >= 0; i--) {
    const d = new Date(today);
    d.setDate(today.getDate() - i);
    const yyyy = d.getFullYear();
    const mm = String(d.getMonth() + 1).padStart(2, '0');
    const dd = String(d.getDate()).padStart(2, '0');
    const dateStr = `${yyyy}-${mm}-${dd}`;

    if (dailyMap[dateStr]) {
      series.push(dailyMap[dateStr]);
    } else {
      series.push({
        date: dateStr,
        input_tokens: 0,
        cached_tokens: 0,
        output_tokens: 0,
        total_tokens: 0,
        requests: 0,
        total_cost_usd: 0.0,
        total_cost_cny: 0.0
      });
    }
  }
  return series;
}

// Compute single-day breakdown
function getDayFilteredData(data, targetDate) {
  if (!targetDate) return null;
  const rate = data.usd_to_cny || 7.25;

  let totalRequests = 0;
  let totalInput = 0;
  let totalCached = 0;
  let totalOutput = 0;
  let totalCostUsd = 0;
  let totalSavingsUsd = 0;
  let totalInputCostUsd = 0;
  let totalCachedCostUsd = 0;
  let totalOutputCostUsd = 0;

  const modelsMap = {};
  const activeConvs = new Set();

  (data.conversations || []).forEach(conv => {
    (conv.requests || []).forEach(req => {
      if (req.datetime && req.datetime.startsWith(targetDate)) {
        totalRequests += 1;
        totalInput += (req.input_tokens || 0);
        totalCached += (req.cached_tokens || 0);
        totalOutput += (req.output_tokens || 0);
        totalCostUsd += (req.total_cost_usd || 0);
        totalSavingsUsd += (req.savings_usd || 0);
        totalInputCostUsd += (req.input_cost_usd || 0);
        totalCachedCostUsd += (req.cached_cost_usd || 0);
        totalOutputCostUsd += (req.output_cost_usd || 0);
        activeConvs.add(conv.conv_id);

        const mName = req.model;
        if (!modelsMap[mName]) {
          modelsMap[mName] = {
            name: mName,
            requests: 0,
            input_tokens: 0,
            cached_tokens: 0,
            output_tokens: 0,
            total_tokens: 0,
            total_cost_usd: 0,
            total_cost_cny: 0,
            platform: conv.platform || 'antigravity',
            pricing_rates: req.pricing_rates || getModelRates(mName)
          };
        }
        modelsMap[mName].requests += 1;
        modelsMap[mName].input_tokens += (req.input_tokens || 0);
        modelsMap[mName].cached_tokens += (req.cached_tokens || 0);
        modelsMap[mName].output_tokens += (req.output_tokens || 0);
        modelsMap[mName].total_tokens += (req.total_tokens || 0);
        modelsMap[mName].total_cost_usd += (req.total_cost_usd || 0);
        modelsMap[mName].total_cost_cny += (req.total_cost_cny || 0);
      }
    });
  });

  const totalTokens = totalInput + totalCached + totalOutput;
  const cacheHitRate = (totalInput + totalCached) > 0 ? ((totalCached / (totalInput + totalCached)) * 100).toFixed(2) : 0;
  const modelsList = Object.values(modelsMap).sort((a, b) => b.total_tokens - a.total_tokens);

  return {
    date: targetDate,
    summary: {
      total_requests: totalRequests,
      input_tokens: totalInput,
      cached_tokens: totalCached,
      output_tokens: totalOutput,
      total_tokens: totalTokens,
      total_cost_usd: totalCostUsd,
      total_cost_cny: totalCostUsd * rate,
      input_cost_usd: totalInputCostUsd,
      cached_cost_usd: totalCachedCostUsd,
      output_cost_usd: totalOutputCostUsd,
      savings_usd: totalSavingsUsd,
      savings_cny: totalSavingsUsd * rate,
      cache_hit_rate: cacheHitRate
    },
    models: modelsList,
    active_conversations_count: activeConvs.size
  };
}

// Compute multi-day time-range filtered breakdown (7d, 30d, all)
function getTimeRangeFilteredData(data, timeRange) {
  if (!data) return null;
  if (timeRange === 'all') {
    return {
      range: 'all',
      summary: data.summary,
      models: data.models,
      active_conversations_count: data.total_conversations
    };
  }

  const daysCount = timeRange === '7d' ? 7 : 30;
  const recentSeries = getRecentDaysSeries(data.daily, daysCount);
  const validDates = new Set(recentSeries.map(s => s.date));
  const rate = data.usd_to_cny || 7.25;

  let totalRequests = 0;
  let totalInput = 0;
  let totalCached = 0;
  let totalOutput = 0;
  let totalCostUsd = 0;
  let totalSavingsUsd = 0;
  let totalInputCostUsd = 0;
  let totalCachedCostUsd = 0;
  let totalOutputCostUsd = 0;

  const modelsMap = {};
  const activeConvs = new Set();

  (data.conversations || []).forEach(conv => {
    (conv.requests || []).forEach(req => {
      if (req.datetime) {
        const reqDate = req.datetime.substring(0, 10);
        if (validDates.has(reqDate)) {
          totalRequests += 1;
          totalInput += (req.input_tokens || 0);
          totalCached += (req.cached_tokens || 0);
          totalOutput += (req.output_tokens || 0);
          totalCostUsd += (req.total_cost_usd || 0);
          totalSavingsUsd += (req.savings_usd || 0);
          totalInputCostUsd += (req.input_cost_usd || 0);
          totalCachedCostUsd += (req.cached_cost_usd || 0);
          totalOutputCostUsd += (req.output_cost_usd || 0);
          activeConvs.add(conv.conv_id);

          const mName = req.model;
          if (!modelsMap[mName]) {
            modelsMap[mName] = {
              name: mName,
              requests: 0,
              input_tokens: 0,
              cached_tokens: 0,
              output_tokens: 0,
              total_tokens: 0,
              total_cost_usd: 0,
              total_cost_cny: 0,
              platform: conv.platform || 'antigravity',
              pricing_rates: req.pricing_rates || getModelRates(mName)
            };
          }
          modelsMap[mName].requests += 1;
          modelsMap[mName].input_tokens += (req.input_tokens || 0);
          modelsMap[mName].cached_tokens += (req.cached_tokens || 0);
          modelsMap[mName].output_tokens += (req.output_tokens || 0);
          modelsMap[mName].total_tokens += (req.total_tokens || 0);
          modelsMap[mName].total_cost_usd += (req.total_cost_usd || 0);
          modelsMap[mName].total_cost_cny += (req.total_cost_cny || 0);
        }
      }
    });
  });

  const totalTokens = totalInput + totalCached + totalOutput;
  const cacheHitRate = (totalInput + totalCached) > 0 ? ((totalCached / (totalInput + totalCached)) * 100).toFixed(2) : 0;
  const modelsList = Object.values(modelsMap).sort((a, b) => b.total_tokens - a.total_tokens);

  return {
    range: timeRange,
    summary: {
      total_requests: totalRequests,
      input_tokens: totalInput,
      cached_tokens: totalCached,
      output_tokens: totalOutput,
      total_tokens: totalTokens,
      total_cost_usd: totalCostUsd,
      total_cost_cny: totalCostUsd * rate,
      input_cost_usd: totalInputCostUsd,
      cached_cost_usd: totalCachedCostUsd,
      output_cost_usd: totalOutputCostUsd,
      savings_usd: totalSavingsUsd,
      savings_cny: totalSavingsUsd * rate,
      cache_hit_rate: cacheHitRate
    },
    models: modelsList,
    active_conversations_count: activeConvs.size
  };
}

let fetchRetryCount = 0;

// Fetch Data
async function loadData(isManual = false) {
  const updateText = document.getElementById('updateTimeText');
  const liveDot = document.getElementById('liveDot');
  
  if (isManual || !currentData) {
    updateText.innerText = '读取中…';
  }

  try {
    const url = `/api/stats?platform=${encodeURIComponent(currentPlatform)}&_t=${Date.now()}`;
    const res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error('网络响应异常: ' + res.statusText);
    const rawData = await res.json();
    currentData = enrichCostData(rawData);
    fetchRetryCount = 0;
    
    renderDashboard(currentData);
    const nowTime = new Date().toTimeString().split(' ')[0];
    updateText.innerText = nowTime;
    liveDot.style.backgroundColor = 'var(--accent-emerald)';
  } catch (err) {
    console.warn('加载统计数据失败，准备重试:', err);
    if (!currentData) {
      updateText.innerText = '连接中…';
      liveDot.style.backgroundColor = 'var(--accent-amber)';
      fetchRetryCount++;
      const nextDelay = fetchRetryCount < 10 ? 600 : 2000;
      if (fetchRetryCount >= 10) {
        updateText.innerText = '载入历史数据…';
      }
      setTimeout(() => loadData(false), nextDelay);
    } else {
      updateText.innerText = '重试中';
      liveDot.style.backgroundColor = 'var(--accent-rose)';
    }
  }
}

// Render Dashboard
function renderDashboard(data) {
  if (!data) return;

  const dateFilterBadge = document.getElementById('dateFilterBadge');
  const selectedDateText = document.getElementById('selectedDateText');

  let activeSummary = data.summary;
  let activeModels = data.models;
  let activeConvCount = data.total_conversations;
  let rangeLabel = '全历史';

  if (selectedDayFilter) {
    const dayData = getDayFilteredData(data, selectedDayFilter);
    if (dayData) {
      activeSummary = dayData.summary;
      activeModels = dayData.models;
      activeConvCount = dayData.active_conversations_count;
    }
    dateFilterBadge.style.display = 'inline-flex';
    selectedDateText.innerText = selectedDayFilter;
    rangeLabel = `单日: ${selectedDayFilter}`;
  } else {
    dateFilterBadge.style.display = 'none';
    if (currentTimeRange === '7d') {
      const rangeData = getTimeRangeFilteredData(data, '7d');
      if (rangeData) {
        activeSummary = rangeData.summary;
        activeModels = rangeData.models;
        activeConvCount = rangeData.active_conversations_count;
      }
      rangeLabel = '近 7 天';
    } else if (currentTimeRange === '30d') {
      const rangeData = getTimeRangeFilteredData(data, '30d');
      if (rangeData) {
        activeSummary = rangeData.summary;
        activeModels = rangeData.models;
        activeConvCount = rangeData.active_conversations_count;
      }
      rangeLabel = '近 30 天';
    } else {
      rangeLabel = '全历史';
    }
  }

  // Update Dynamic Metric Card Labels & Section Title
  const rangeSuffix = `<span class="metric-range">${rangeLabel}</span>`;
  const cardLabels = {
    labelCardCost: '预估费用',
    labelCardTotal: 'Token 总量',
    labelCardCached: '缓存读取',
    labelCardRequests: 'API 请求',
    modelsSectionTitle: '模型明细'
  };
  Object.entries(cardLabels).forEach(([id, text]) => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = `<span>${text}</span>${rangeSuffix}`;
  });

  // 1. 4 Metric Cards
  document.getElementById('cardTotalCost').innerText = formatMoney(activeSummary.total_cost_usd, activeSummary.total_cost_cny);
  document.getElementById('cardTotalCostSub').innerText =
    `输入 ${formatMoney(activeSummary.input_cost_usd)} · 缓存 ${formatMoney(activeSummary.cached_cost_usd)} · 输出 ${formatMoney(activeSummary.output_cost_usd)}`;

  const cardSavings = document.getElementById('cardSavings');
  if (cardSavings) cardSavings.innerText = formatMoney(activeSummary.savings_usd, activeSummary.savings_cny);
  const cardSavingsSub = document.getElementById('cardSavingsSub');
  if (cardSavingsSub) cardSavingsSub.innerText = 
    `上下文缓存减免节省约 ${formatMoney(activeSummary.savings_usd, activeSummary.savings_cny)}`;

  // Total Tokens
  document.getElementById('cardTotalTokens').innerText = formatCompact(activeSummary.total_tokens);
  document.getElementById('cardTotalTokensSub').innerText = formatNumber(activeSummary.total_tokens);

  // Cached Tokens
  document.getElementById('cardCachedTokens').innerText = formatCompact(activeSummary.cached_tokens);
  document.getElementById('cacheRateVal').innerText = `${activeSummary.cache_hit_rate}%`;

  // Requests
  document.getElementById('cardRequests').innerText = formatNumber(activeSummary.total_requests);
  document.getElementById('convCountVal').innerText = activeConvCount;
  document.getElementById('btnConvCountBadge').innerText = `${data.total_conversations}`;
  document.getElementById('modalConvCount').innerText = `${data.total_conversations} 个会话`;

  const srcText = {
    chatgpt: '~/.codex · ~/.cc-switch',
    antigravity: '~/.gemini/antigravity',
    claude: '~/.claude/projects'
  }[currentPlatform] || 'Antigravity · Codex · Claude Code';
  document.getElementById('footerPath').innerText = `按官方单价折算 · ${srcText}`;

  // 2. Render Charts (models sorted by cost so colors stay consistent between donut and cards)
  const sortedModels = sortModelsByCost(activeModels);
  modelColorMap = {};
  sortedModels.forEach((m, i) => { modelColorMap[m.name] = MODEL_PALETTE[i % MODEL_PALETTE.length]; });

  renderDailyTrend(data.daily);
  renderModelChart(sortedModels);

  // 3. Render Models Grid
  renderModelsGrid(sortedModels, activeSummary.total_tokens);

  // 4. Update Filter Dropdowns
  updateFilterOptions(data);

  // 5. Render Conversations Table (Inside Modal)
  renderConvsTable(data.conversations);
}

// Render Daily Trend (Dispatches to 7d/30d Bar Chart or All-Time Calendar Heatmap)
function renderDailyTrend(dailyData) {
  const chartCanvas = document.getElementById('dailyTrendChart');
  const heatmapContainer = document.getElementById('calendarHeatmapContainer');
  const tipText = document.getElementById('chartTipText');

  if (currentTimeRange === 'all') {
    // Destroy before hiding: Chart.js restores the canvas's original inline style on destroy
    if (dailyChartInstance) {
      dailyChartInstance.destroy();
      dailyChartInstance = null;
    }
    if (chartCanvas) chartCanvas.style.display = 'none';
    if (heatmapContainer) {
      heatmapContainer.style.display = 'flex';
      renderCalendarHeatmap(dailyData);
    }
    if (tipText) tipText.innerText = '点击方格筛选单日';
  } else {
    if (heatmapContainer) heatmapContainer.style.display = 'none';
    if (chartCanvas) chartCanvas.style.display = 'block';
    const days = currentTimeRange === '7d' ? 7 : 30;
    if (tipText) tipText.innerText = selectedDayFilter ? '' : '点击柱子筛选单日';
    renderDailyBarChart(dailyData, days);
  }
}

// Render Bar Chart for 7 Days or 30 Days
function renderDailyBarChart(dailyData, daysCount = 7) {
  const canvas = document.getElementById('dailyTrendChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  
  const chartDaily = getRecentDaysSeries(dailyData, daysCount);
  const labels = chartDaily.map(d => d.date);
  const isCost = currentChartMode === 'cost';
  const t = chartTheme();
  const weekdayNames = ['日', '一', '二', '三', '四', '五', '六'];
  const currencyPrefix = currentCurrency === 'CNY' ? '¥' : '$';

  // When a day is selected, fade the other days instead of outlining the selected one
  const shade = (color) => chartDaily.map(d => (selectedDayFilter && d.date !== selectedDayFilter) ? withAlpha(color, 0.28) : color);
  const barShape = {
    borderRadius: daysCount === 7 ? 4 : 2,
    borderSkipped: false,
    maxBarThickness: daysCount === 7 ? 44 : 14,
    categoryPercentage: 0.72
  };

  // baseColor keeps legend swatches at full strength while bars are faded
  let datasets;
  if (isCost) {
    datasets = [{
      label: '当日费用',
      data: chartDaily.map(d => currentCurrency === 'CNY' ? d.total_cost_cny : d.total_cost_usd),
      backgroundColor: shade(t.money),
      baseColor: t.money,
      ...barShape
    }];
  } else {
    datasets = [
      { label: '缓存读取', data: chartDaily.map(d => d.cached_tokens), backgroundColor: shade(t.cached), baseColor: t.cached, stack: 'tokens', ...barShape },
      { label: '未缓存输入', data: chartDaily.map(d => d.input_tokens), backgroundColor: shade(t.input), baseColor: t.input, stack: 'tokens', ...barShape },
      { label: '输出', data: chartDaily.map(d => d.output_tokens), backgroundColor: shade(t.output), baseColor: t.output, stack: 'tokens', ...barShape }
    ];
  }

  if (dailyChartInstance) {
    dailyChartInstance.destroy();
  }

  const tickFont = { family: 'Plus Jakarta Sans', size: 11 };

  dailyChartInstance = new Chart(ctx, {
    type: 'bar',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 250 },
      interaction: { mode: 'index', intersect: false },
      onClick: (event, elements) => {
        if (elements && elements.length > 0) {
          const clickedDate = labels[elements[0].index];
          selectedDayFilter = selectedDayFilter === clickedDate ? null : clickedDate;
          renderDashboard(currentData);
        }
      },
      onHover: (event, elements) => {
        event.native.target.style.cursor = elements.length ? 'pointer' : 'default';
      },
      plugins: {
        legend: {
          display: !isCost,
          position: 'top',
          align: 'end',
          labels: {
            color: t.text,
            font: tickFont,
            usePointStyle: true,
            pointStyle: 'rectRounded',
            boxWidth: 8,
            boxHeight: 8,
            padding: 12,
            generateLabels: (chart) => Chart.defaults.plugins.legend.labels.generateLabels(chart).map(l => ({
              ...l,
              fillStyle: chart.data.datasets[l.datasetIndex].baseColor,
              strokeStyle: 'transparent'
            }))
          }
        },
        tooltip: {
          ...chartTooltipStyle(t),
          callbacks: {
            title: (items) => {
              const dt = items[0].label;
              const dateObj = new Date(dt + 'T00:00:00');
              return isNaN(dateObj.getDay()) ? dt : `${dt}  周${weekdayNames[dateObj.getDay()]}`;
            },
            label: (context) => isCost
              ? ` ${context.dataset.label}  ${currencyPrefix}${Number(context.raw).toFixed(2)}`
              : ` ${context.dataset.label}  ${formatCompact(context.raw)}`,
            footer: (items) => {
              if (isCost || !items || items.length === 0) return '';
              let total = 0, cached = 0, input = 0;
              items.forEach(item => {
                const val = Number(item.raw) || 0;
                total += val;
                if (item.datasetIndex === 0) cached = val;
                if (item.datasetIndex === 1) input = val;
              });
              const hitRate = (cached + input) > 0 ? ((cached / (cached + input)) * 100).toFixed(1) : 0;
              return `合计 ${formatCompact(total)} · 缓存命中 ${hitRate}%`;
            }
          }
        }
      },
      scales: {
        x: {
          stacked: !isCost,
          grid: { display: false },
          border: { display: false },
          ticks: {
            color: t.text,
            font: tickFont,
            maxRotation: 0,
            autoSkipPadding: 8,
            callback: function(val, index) {
              const full = labels[index];
              if (!full) return '';
              if (daysCount === 7) {
                const dateObj = new Date(full + 'T00:00:00');
                return isNaN(dateObj.getDay()) ? full.substring(5) : [full.substring(5), `周${weekdayNames[dateObj.getDay()]}`];
              }
              return full.substring(5);
            }
          }
        },
        y: {
          stacked: !isCost,
          grid: { color: t.grid, drawTicks: false },
          border: { display: false },
          ticks: {
            color: t.text,
            font: tickFont,
            padding: 8,
            maxTicksLimit: 5,
            callback: (value) => isCost ? currencyPrefix + Number(value).toFixed(0) : formatAxisTokens(value)
          }
        }
      }
    }
  });
}

// Render All-Time GitHub-style Calendar Heatmap Activity Matrix
function renderCalendarHeatmap(dailyData) {
  const container = document.getElementById('calendarHeatmapContainer');
  if (!container) return;

  const dailyMap = {};
  let activeDaysCount = 0;
  let peakVal = 0;
  let peakDate = '';
  const isCost = currentChartMode === 'cost';

  (dailyData || []).forEach(d => {
    dailyMap[d.date] = d;
    const val = isCost 
      ? (currentCurrency === 'CNY' ? d.total_cost_cny : d.total_cost_usd)
      : d.total_tokens;
    if (val > 0) {
      activeDaysCount++;
      if (val > peakVal) {
        peakVal = val;
        peakDate = d.date;
      }
    }
  });

  // Determine Timeline Boundaries
  const today = new Date();
  let startDate = new Date();
  const sortedDates = Object.keys(dailyMap).sort();
  if (sortedDates.length > 0) {
    startDate = new Date(sortedDates[0] + 'T00:00:00');
  } else {
    startDate.setDate(today.getDate() - 90);
  }

  // Ensure start date is on Monday
  const startDay = startDate.getDay();
  const startOffset = startDay === 0 ? 6 : startDay - 1; // 0=Mon, 6=Sun
  startDate.setDate(startDate.getDate() - startOffset);

  // Ensure end date is on Sunday (at least today)
  const endDate = new Date(today);
  const endDay = endDate.getDay();
  const endOffset = endDay === 0 ? 0 : 7 - endDay;
  endDate.setDate(endDate.getDate() + endOffset);

  const totalDays = Math.max(7, Math.round((endDate - startDate) / (1000 * 60 * 60 * 24)) + 1);
  const totalWeeks = Math.ceil(totalDays / 7);

  // Determine Level Thresholds
  const maxVal = Math.max(1, peakVal);
  function getLevel(val) {
    if (!val || val <= 0) return 0;
    if (val <= maxVal * 0.15) return 1;
    if (val <= maxVal * 0.40) return 2;
    if (val <= maxVal * 0.75) return 3;
    return 4;
  }

  // Prepare Floating Tooltip
  let tooltip = document.getElementById('heatmapTooltip');
  if (!tooltip) {
    tooltip = document.createElement('div');
    tooltip.id = 'heatmapTooltip';
    tooltip.className = 'heatmap-tooltip';
    tooltip.style.opacity = '0';
    document.body.appendChild(tooltip);
  }

  const monthNames = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'];
  const weekdayNames = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];

  // Month Labels Row Calculation
  let monthLabelsHtml = '';
  let lastMonth = -1;

  // One slot per week column so labels line up with the cells
  for (let w = 0; w < totalWeeks; w++) {
    const weekStart = new Date(startDate);
    weekStart.setDate(startDate.getDate() + w * 7);
    const m = weekStart.getMonth();
    const label = m !== lastMonth ? monthNames[m] : '';
    lastMonth = m;
    monthLabelsHtml += `<span class="heatmap-month-label">${label}</span>`;
  }

  // Build Grid Body
  let weeksColsHtml = '';
  for (let w = 0; w < totalWeeks; w++) {
    let daysInWeekHtml = '';
    for (let d = 0; d < 7; d++) {
      const cellDate = new Date(startDate);
      cellDate.setDate(startDate.getDate() + (w * 7 + d));
      
      const yyyy = cellDate.getFullYear();
      const mm = String(cellDate.getMonth() + 1).padStart(2, '0');
      const dd = String(cellDate.getDate()).padStart(2, '0');
      const dateStr = `${yyyy}-${mm}-${dd}`;
      const isFuture = cellDate > today;

      if (isFuture) {
        daysInWeekHtml += `<div class="heatmap-cell level-0" style="opacity: 0.15; cursor: default;"></div>`;
      } else {
        const entry = dailyMap[dateStr];
        const val = entry ? (isCost ? (currentCurrency === 'CNY' ? entry.total_cost_cny : entry.total_cost_usd) : entry.total_tokens) : 0;
        const level = getLevel(val);
        const isSelected = selectedDayFilter === dateStr;

        daysInWeekHtml += `<div class="heatmap-cell level-${level} ${isSelected ? 'active-selected' : ''}" data-date="${dateStr}"></div>`;
      }
    }
    weeksColsHtml += `<div class="heatmap-week-col">${daysInWeekHtml}</div>`;
  }

  const peakText = isCost 
    ? (currentCurrency === 'CNY' ? `¥${peakVal.toFixed(2)}` : `$${peakVal.toFixed(2)}`)
    : formatCompact(peakVal);

  container.innerHTML = `
    <div class="heatmap-scroll-area">
      <div class="heatmap-months-row">${monthLabelsHtml}</div>
      <div class="heatmap-grid-body">
        <div class="heatmap-weekdays-col">
          <span class="heatmap-weekday-label">一</span>
          <span class="heatmap-weekday-label"></span>
          <span class="heatmap-weekday-label">三</span>
          <span class="heatmap-weekday-label"></span>
          <span class="heatmap-weekday-label">五</span>
          <span class="heatmap-weekday-label"></span>
          <span class="heatmap-weekday-label">日</span>
        </div>
        <div class="heatmap-weeks-track">${weeksColsHtml}</div>
      </div>
    </div>
    <div class="heatmap-footer">
      <div class="heatmap-stats-summary">
        <span>覆盖 <b>${totalDays}</b> 天</span>
        <span>活跃 <b>${activeDaysCount}</b> 天</span>
        <span>峰值 <b>${peakText}</b>${peakDate ? ` · ${peakDate}` : ''}</span>
      </div>
      <div class="heatmap-legend">
        <span class="legend-label">少</span>
        <div class="legend-box heatmap-cell level-0"></div>
        <div class="legend-box heatmap-cell level-1"></div>
        <div class="legend-box heatmap-cell level-2"></div>
        <div class="legend-box heatmap-cell level-3"></div>
        <div class="legend-box heatmap-cell level-4"></div>
        <span class="legend-label">多</span>
      </div>
    </div>
  `;

  // Scale cells to the available space (7 rows tall, totalWeeks columns wide)
  const area = container.querySelector('.heatmap-scroll-area');
  const fitByHeight = (area.clientHeight - 22) / 7;
  const fitByWidth = (area.clientWidth - 24) / totalWeeks;
  const cellSize = Math.max(10, Math.min(24, Math.floor(Math.min(fitByHeight, fitByWidth)) - 3));
  container.style.setProperty('--cell', `${cellSize}px`);

  // Attach Interaction Events
  const cells = container.querySelectorAll('.heatmap-cell[data-date]');
  cells.forEach(cell => {
    const dt = cell.dataset.date;
    const entry = dailyMap[dt];

    cell.addEventListener('mouseenter', (e) => {
      const dateObj = new Date(dt + 'T00:00:00');
      const dayIdx = dateObj.getDay();
      const wkName = weekdayNames[dayIdx === 0 ? 6 : dayIdx - 1] || '';

      let content = `<div class="tooltip-date">${dt}  ${wkName}</div>`;
      if (entry && entry.requests > 0) {
        const costStr = formatMoney(entry.total_cost_usd, entry.total_cost_cny);
        const hitRate = (entry.cached_tokens + entry.input_tokens) > 0 
          ? ((entry.cached_tokens / (entry.cached_tokens + entry.input_tokens)) * 100).toFixed(1) 
          : 0;

        content += `
          <div class="tooltip-row"><span>费用</span> <b>${costStr}</b></div>
          <div class="tooltip-row"><span>Token 总量</span> <b>${formatCompact(entry.total_tokens)}</b></div>
          <div class="tooltip-row"><span>缓存读取</span> <b>${formatCompact(entry.cached_tokens)} · ${hitRate}%</b></div>
          <div class="tooltip-row"><span>未缓存输入</span> <b>${formatCompact(entry.input_tokens)}</b></div>
          <div class="tooltip-row"><span>输出</span> <b>${formatCompact(entry.output_tokens)}</b></div>
          <div class="tooltip-row"><span>API 请求</span> <b>${formatNumber(entry.requests)}</b></div>
          <div class="tooltip-hint">点击筛选这一天</div>
        `;
      } else {
        content += `<div class="tooltip-hint" style="border:none; margin:0; padding:0;">无记录</div>`;
      }

      tooltip.innerHTML = content;
      tooltip.style.opacity = '1';
      updateTooltipPos(e);
    });

    cell.addEventListener('mousemove', updateTooltipPos);

    cell.addEventListener('mouseleave', () => {
      tooltip.style.opacity = '0';
    });

    cell.addEventListener('click', () => {
      if (selectedDayFilter === dt) {
        selectedDayFilter = null;
      } else {
        selectedDayFilter = dt;
      }
      renderDashboard(currentData);
    });
  });

  function updateTooltipPos(e) {
    const x = e.clientX + 14;
    const y = e.clientY + 14;
    tooltip.style.left = `${Math.min(window.innerWidth - 240, x)}px`;
    tooltip.style.top = `${Math.min(window.innerHeight - 160, y)}px`;
  }
}

// Render Model Cost Share (donut + HTML legend). Expects models sorted by cost.
function renderModelChart(modelsData) {
  const ctx = document.getElementById('modelShareChart').getContext('2d');
  const legendEl = document.getElementById('modelShareLegend');
  const totalEl = document.getElementById('modelShareTotal');

  if (modelChartInstance) {
    modelChartInstance.destroy();
    modelChartInstance = null;
  }

  const models = (modelsData || []).filter(m => (modelCost(m) || 0) > 0);
  const total = models.reduce((s, m) => s + (modelCost(m) || 0), 0);
  const prefix = currentCurrency === 'CNY' ? '¥' : '$';

  const totalUsd = models.reduce((s, m) => s + (m.total_cost_usd || 0), 0);
  const totalCny = models.reduce((s, m) => s + (m.total_cost_cny || 0), 0);
  totalEl.innerText = total > 0 ? formatMoney(totalUsd, totalCny, total >= 1000 ? 0 : 2) : '—';

  if (models.length === 0) {
    legendEl.innerHTML = '<li class="models-empty">暂无数据</li>';
    return;
  }

  const t = chartTheme();
  const colors = models.map(m => modelColorMap[m.name] || MODEL_PALETTE[0]);

  modelChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: models.map(m => m.name),
      datasets: [{
        data: models.map(m => modelCost(m)),
        backgroundColor: colors,
        borderColor: t.surface,
        borderWidth: 2,
        hoverOffset: 3
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '74%',
      animation: { duration: 250 },
      layout: { padding: 4 },
      plugins: {
        legend: { display: false },
        tooltip: {
          ...chartTooltipStyle(t),
          callbacks: {
            label: (context) => ` ${prefix}${Number(context.raw).toFixed(2)} · ${((context.raw / total) * 100).toFixed(1)}%`
          }
        }
      }
    }
  });

  legendEl.innerHTML = models.map((m, i) => `
    <li title="${m.name}">
      <span class="swatch" style="background:${colors[i]}"></span>
      <span class="name">${m.name}</span>
      <span class="val">${formatMoney(m.total_cost_usd, m.total_cost_cny)}</span>
      <span class="pct">${((modelCost(m) / total) * 100).toFixed(1)}%</span>
    </li>
  `).join('');
}

// Render Models Grid. Expects models sorted by cost.
function renderModelsGrid(models, totalTokens) {
  const container = document.getElementById('modelsContainer');
  container.innerHTML = '';

  if (!models || models.length === 0) {
    container.innerHTML = '<div class="models-empty">暂无模型调用数据</div>';
    return;
  }

  models.forEach(m => {
    const pct = totalTokens > 0 ? ((m.total_tokens / totalTokens) * 100).toFixed(1) : 0;
    const inputPct = m.total_tokens > 0 ? ((m.input_tokens / m.total_tokens) * 100) : 0;
    const cachePct = m.total_tokens > 0 ? ((m.cached_tokens / m.total_tokens) * 100) : 0;
    const outPct = m.total_tokens > 0 ? ((m.output_tokens / m.total_tokens) * 100) : 0;

    const rates = m.pricing_rates || getModelRates(m.name);
    const color = modelColorMap[m.name] || MODEL_PALETTE[0];
    const platformName = PLATFORM_NAMES[m.platform] || PLATFORM_NAMES.antigravity;

    const card = document.createElement('div');
    card.className = 'model-compact-card';
    card.title = `${m.name} · ${platformName}`;
    card.innerHTML = `
      <div class="model-card-top">
        <span class="model-title">
          <span class="swatch" style="background:${color}"></span>
          <span class="name">${m.name}</span>
        </span>
        <span class="model-cost-badge">${formatMoney(m.total_cost_usd, m.total_cost_cny)}</span>
      </div>

      <div class="model-metrics-line">
        <span><b>${formatNumber(m.requests)}</b> 次</span>
        <span class="sep">·</span>
        <span><b>${formatCompact(m.total_tokens)}</b> Token</span>
        <span class="sep">·</span>
        <span>占 ${pct}%</span>
      </div>

      <div class="model-progress-wrap" title="缓存读取 ${cachePct.toFixed(1)}% · 未缓存输入 ${inputPct.toFixed(1)}% · 输出 ${outPct.toFixed(1)}%">
        <div class="model-progress-bar" style="width: ${cachePct}%; background-color: var(--series-cached);"></div>
        <div class="model-progress-bar" style="width: ${inputPct}%; background-color: var(--series-input);"></div>
        <div class="model-progress-bar" style="width: ${outPct}%; background-color: var(--series-output);"></div>
      </div>

      <div class="model-price-footer">
        ${platformName} · $${formatRate(rates.input)} / $${formatRate(rates.cached)} / $${formatRate(rates.output)} 每百万
      </div>
    `;
    container.appendChild(card);
  });
}

// Update Filter Options
function updateFilterOptions(data) {
  const modelSelect = document.getElementById('modelFilterSelect');
  const currentModel = modelSelect.value;
  
  const models = new Set();
  const workspaces = new Set();

  data.conversations.forEach(c => {
    (c.models || []).forEach(m => models.add(m));
    const ws = c.workspace || c.repo;
    if (ws) workspaces.add(ws);
  });

  modelSelect.innerHTML = '<option value="">全部模型</option>';
  models.forEach(m => {
    const opt = document.createElement('option');
    opt.value = m;
    opt.innerText = m;
    if (m === currentModel) opt.selected = true;
    modelSelect.appendChild(opt);
  });

  const wsSelect = document.getElementById('workspaceFilterSelect');
  const currentWs = wsSelect.value;
  wsSelect.innerHTML = '<option value="">全部工作区</option>';
  workspaces.forEach(w => {
    const opt = document.createElement('option');
    opt.value = w;
    opt.innerText = w;
    if (w === currentWs) opt.selected = true;
    wsSelect.appendChild(opt);
  });
}

// Render Conversations Table (Inside Modal)
function renderConvsTable(conversations) {
  const tbody = document.getElementById('convsTableBody');
  const searchQuery = (document.getElementById('convSearchInput').value || '').trim().toLowerCase();
  const selectedPlatform = document.getElementById('modalPlatformFilterSelect') ? document.getElementById('modalPlatformFilterSelect').value : '';
  const selectedModel = document.getElementById('modelFilterSelect').value;
  const selectedWs = document.getElementById('workspaceFilterSelect').value;

  if (!conversations || conversations.length === 0) {
    tbody.innerHTML = '<tr><td colspan="11" class="table-empty">暂无会话记录</td></tr>';
    return;
  }

  // Filter
  const filtered = conversations.filter(c => {
    if (selectedPlatform && c.platform !== selectedPlatform) return false;

    if (searchQuery) {
      const matchTitle = (c.title || '').toLowerCase().includes(searchQuery);
      const matchId = (c.conv_id || '').toLowerCase().includes(searchQuery);
      const matchWs = (c.workspace || '').toLowerCase().includes(searchQuery) || (c.repo || '').toLowerCase().includes(searchQuery);
      const matchModel = (c.models || []).some(m => m.toLowerCase().includes(searchQuery));
      if (!matchTitle && !matchId && !matchWs && !matchModel) return false;
    }
    if (selectedModel) {
      if (!(c.models || []).includes(selectedModel)) return false;
    }
    if (selectedWs) {
      const ws = c.workspace || c.repo;
      if (ws !== selectedWs) return false;
    }
    return true;
  });

  if (filtered.length === 0) {
    tbody.innerHTML = '<tr><td colspan="11" class="table-empty">无匹配的会话</td></tr>';
    return;
  }

  tbody.innerHTML = '';

  filtered.forEach(c => {
    const isExpanded = expandedConvId === c.conv_id;
    const tr = document.createElement('tr');
    tr.className = `conv-row ${isExpanded ? 'expanded' : ''}`;
    tr.dataset.cid = c.conv_id;

    const convModels = c.models || [];
    const modelTags = convModels.slice(0, 1).map(m => `<span class="tag ${getModelTagClass(m)}">${m}</span>`).join('')
      + (convModels.length > 1 ? `<span class="tag" title="${convModels.slice(1).join(', ')}">+${convModels.length - 1}</span>` : '');

    const platformBadge = getPlatformBadge(c.platform);
    const wsDisplay = c.workspace || c.repo || '默认工作区';

    const wsShort = wsDisplay.split(/[\\/]/).filter(Boolean).pop() || wsDisplay;

    tr.innerHTML = `
      <td style="text-align:center;">
        <span class="expand-icon"><svg class="icon" viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></svg></span>
      </td>
      <td title="${c.title}">
        <div class="conv-title-cell">
          ${platformBadge}
          <div class="conv-title-text">${c.title}</div>
        </div>
        <div class="conv-sub-text">${c.conv_id.substring(0, 8)}</div>
      </td>
      <td>
        <span class="tag tag-workspace" title="${wsDisplay}">${wsShort}</span>
      </td>
      <td>
        <div style="display:flex; gap:4px;">${modelTags}</div>
      </td>
      <td class="num">${formatNumber(c.total_requests)}</td>
      <td class="num">${formatCompact(c.input_tokens)}</td>
      <td class="num cell-cached">${formatCompact(c.cached_tokens)}</td>
      <td class="num">${formatCompact(c.output_tokens)}</td>
      <td class="num cell-strong">${formatCompact(c.total_tokens)}</td>
      <td class="num cell-money">${formatMoney(c.total_cost_usd, c.total_cost_cny)}</td>
      <td class="num cell-time">${c.last_time ? c.last_time.substring(5, 16) : '—'}</td>
    `;

    tr.addEventListener('click', () => {
      if (expandedConvId === c.conv_id) {
        expandedConvId = null;
      } else {
        expandedConvId = c.conv_id;
      }
      renderConvsTable(currentData.conversations);
    });

    tbody.appendChild(tr);

    // If expanded, add sub-row
    if (isExpanded) {
      const detailTr = document.createElement('tr');
      detailTr.className = 'conv-detail-row';
      const detailTd = document.createElement('td');
      detailTd.colSpan = 11;
      detailTd.style.padding = '0';

      const requestsList = c.requests || [];
      let reqRowsHtml = '';
      requestsList.forEach((r) => {
        reqRowsHtml += `
          <tr>
            <td class="num" style="color:var(--text-muted);">${r.idx}</td>
            <td>${r.datetime && r.datetime.length > 5 ? r.datetime.substring(5) : r.datetime}</td>
            <td>${r.model}</td>
            <td class="num">${formatNumber(r.input_tokens)}</td>
            <td class="num cell-cached">${formatNumber(r.cached_tokens)}</td>
            <td class="num">${formatNumber(r.thoughts_tokens || 0)}</td>
            <td class="num">${formatNumber(r.output_tokens)}</td>
            <td class="num cell-strong">${formatNumber(r.total_tokens)}</td>
            <td class="num cell-money">${formatMoney(r.total_cost_usd, r.total_cost_cny)}</td>
          </tr>
        `;
      });

      detailTd.innerHTML = `
        <div class="requests-detail-box">
          <div class="requests-detail-header">
            <div>${getPlatformBadge(c.platform, true)} <b>${requestsList.length}</b> 次调用 · 合计 <b>${formatMoney(c.total_cost_usd, c.total_cost_cny)}</b></div>
            <div class="mono">${c.conv_id}</div>
          </div>
          <div class="requests-scroll">
            <table class="requests-subtable">
              <thead>
                <tr>
                  <th class="num" style="width: 40px;">#</th>
                  <th>时间</th>
                  <th>模型</th>
                  <th class="num">未缓存输入</th>
                  <th class="num">缓存读取</th>
                  <th class="num">思维链</th>
                  <th class="num">输出</th>
                  <th class="num">总 Token</th>
                  <th class="num">费用</th>
                </tr>
              </thead>
              <tbody>
                ${reqRowsHtml}
              </tbody>
            </table>
          </div>
        </div>
      `;
      detailTr.appendChild(detailTd);
      tbody.appendChild(detailTr);
    }
  });
}

// Auto-Refresh Setup
function setupAutoRefresh() {
  const select = document.getElementById('autoRefreshSelect');
  
  function updateInterval() {
    if (refreshTimer) {
      clearInterval(refreshTimer);
      refreshTimer = null;
    }
    const sec = parseInt(select.value, 10);
    if (sec > 0) {
      refreshTimer = setInterval(() => {
        loadData(false);
      }, sec * 1000);
    }
  }

  select.addEventListener('change', updateInterval);
  updateInterval();
}

// Theme Toggle
function setupTheme() {
  const btn = document.getElementById('themeToggleBtn');
  const savedTheme = localStorage.getItem('antigravity_token_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', savedTheme);

  btn.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('antigravity_token_theme', next);
    
    // Charts read theme colors at render time, so redraw everything
    if (currentData) renderDashboard(currentData);
  });
}

// Setup Platform, Currency and Chart Mode Toggles
function setupCurrencyAndModes() {
  // Platform Toggle
  const platformButtons = document.querySelectorAll('#platformToggleGroup .btn-platform');
  platformButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      platformButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      currentPlatform = btn.dataset.platform;
      selectedDayFilter = null; // reset day filter when switching platform
      loadData(true);
    });
  });

  const cnyBtn = document.getElementById('currencyCnyBtn');
  const usdBtn = document.getElementById('currencyUsdBtn');

  cnyBtn.addEventListener('click', () => {
    currentCurrency = 'CNY';
    cnyBtn.classList.add('active');
    usdBtn.classList.remove('active');
    if (currentData) renderDashboard(currentData);
  });

  usdBtn.addEventListener('click', () => {
    currentCurrency = 'USD';
    usdBtn.classList.add('active');
    cnyBtn.classList.remove('active');
    if (currentData) renderDashboard(currentData);
  });

  // Time Range Toggle: 7d vs 30d vs All (Heatmap)
  const btnRange7 = document.getElementById('viewRange7');
  const btnRange30 = document.getElementById('viewRange30');
  const btnRangeAll = document.getElementById('viewRangeAll');

  if (btnRange7 && btnRange30 && btnRangeAll) {
    btnRange7.addEventListener('click', () => {
      currentTimeRange = '7d';
      selectedDayFilter = null;
      btnRange7.classList.add('active');
      btnRange30.classList.remove('active');
      btnRangeAll.classList.remove('active');
      if (currentData) renderDashboard(currentData);
    });

    btnRange30.addEventListener('click', () => {
      currentTimeRange = '30d';
      selectedDayFilter = null;
      btnRange30.classList.add('active');
      btnRange7.classList.remove('active');
      btnRangeAll.classList.remove('active');
      if (currentData) renderDashboard(currentData);
    });

    btnRangeAll.addEventListener('click', () => {
      currentTimeRange = 'all';
      selectedDayFilter = null;
      btnRangeAll.classList.add('active');
      btnRange7.classList.remove('active');
      btnRange30.classList.remove('active');
      if (currentData) renderDashboard(currentData);
    });
  }

  // Chart Mode: Token vs Cost
  const btnTokens = document.getElementById('chartModeTokens');
  const btnCost = document.getElementById('chartModeCost');

  btnTokens.addEventListener('click', () => {
    currentChartMode = 'tokens';
    btnTokens.classList.add('active');
    btnCost.classList.remove('active');
    if (currentData) {
      renderDailyTrend(currentData.daily);
    }
  });

  btnCost.addEventListener('click', () => {
    currentChartMode = 'cost';
    btnCost.classList.add('active');
    btnTokens.classList.remove('active');
    if (currentData) {
      renderDailyTrend(currentData.daily);
    }
  });
}

// Modal Handlers (按键调出会话明细)
function setupModal() {
  const modal = document.getElementById('convsModal');
  const openBtn = document.getElementById('openConvsModalBtn');
  const closeBtn = document.getElementById('closeConvsModalBtn');
  const bottomCloseBtn = document.getElementById('modalBottomCloseBtn');

  function openModal() {
    modal.style.display = 'flex';
    if (currentData) {
      renderConvsTable(currentData.conversations);
    }
  }

  function closeModal() {
    modal.style.display = 'none';
  }

  openBtn.addEventListener('click', openModal);
  closeBtn.addEventListener('click', closeModal);
  bottomCloseBtn.addEventListener('click', closeModal);

  modal.addEventListener('click', (e) => {
    if (e.target === modal) {
      closeModal();
    }
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modal.style.display === 'flex') {
      closeModal();
    }
  });
}

// Setup Event Listeners
function setupEvents() {
  document.getElementById('refreshBtn').addEventListener('click', () => {
    loadData(true);
  });

  const resetDayBtn = document.getElementById('resetDateFilterBtn');
  if (resetDayBtn) {
    resetDayBtn.addEventListener('click', () => {
      selectedDayFilter = null;
      renderDashboard(currentData);
    });
  }

  document.getElementById('exportCsvBtn').addEventListener('click', () => {
    window.location.href = `/api/export/csv?type=conversations&platform=${encodeURIComponent(currentPlatform)}`;
  });

  document.getElementById('exportReqsCsvBtn').addEventListener('click', () => {
    window.location.href = `/api/export/csv?type=requests&platform=${encodeURIComponent(currentPlatform)}`;
  });

  document.getElementById('exportJsonBtn').addEventListener('click', () => {
    window.location.href = `/api/export/json?platform=${encodeURIComponent(currentPlatform)}`;
  });

  document.getElementById('convSearchInput').addEventListener('input', () => {
    if (currentData) renderConvsTable(currentData.conversations);
  });

  const modalPlatSelect = document.getElementById('modalPlatformFilterSelect');
  if (modalPlatSelect) {
    modalPlatSelect.addEventListener('change', () => {
      if (currentData) renderConvsTable(currentData.conversations);
    });
  }

  document.getElementById('modelFilterSelect').addEventListener('change', () => {
    if (currentData) renderConvsTable(currentData.conversations);
  });

  document.getElementById('workspaceFilterSelect').addEventListener('change', () => {
    if (currentData) renderConvsTable(currentData.conversations);
  });
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  try {
    if (typeof window.resizeTo === 'function') {
      // If opened in standalone app mode or window is stretched vertically
      if (window.outerWidth > 1150 || window.outerHeight > 760 || (window.outerHeight > 0 && window.outerHeight > window.outerWidth * 0.75)) {
        window.resizeTo(1024, 710);
      }
    }
  } catch (e) {}

  setupTheme();
  setupCurrencyAndModes();
  setupModal();
  setupEvents();
  setupAutoRefresh();
  loadData(true);
});

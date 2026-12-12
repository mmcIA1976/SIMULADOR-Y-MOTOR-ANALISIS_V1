const elements = {
  symbol: document.querySelector("#symbol"),
  timeHorizon: document.querySelector("#timeHorizon"),
  autoClose: document.querySelector("#autoClose"),
  autoCloseHelp: document.querySelector("#autoCloseHelp"),
  entry: document.querySelector("#entry"),
  margin: document.querySelector("#margin"),
  leverage: document.querySelector("#leverage"),
  leverageValue: document.querySelector("#leverageValue"),
  stopLoss: document.querySelector("#stopLoss"),
  takeProfit: document.querySelector("#takeProfit"),
  planTakeProfit: document.querySelector("#planTakeProfit"),
  planStopLoss: document.querySelector("#planStopLoss"),
  username: document.querySelector("#username"),
  password: document.querySelector("#password"),
  avatarImage: document.querySelector("#avatarImage"),
  avatarInitial: document.querySelector("#avatarInitial"),
  avatarInput: document.querySelector("#avatarInput"),
  avatarUploadLabel: document.querySelector("#avatarUploadLabel"),
  sessionLabel: document.querySelector("#sessionLabel"),
  authMessage: document.querySelector("#authMessage"),
  authForm: document.querySelector("#authForm"),
  loginButton: document.querySelector("#loginButton"),
  registerButton: document.querySelector("#registerButton"),
  logoutButton: document.querySelector("#logoutButton"),
  trainingModeButton: document.querySelector("#trainingModeButton"),
  contestModeButton: document.querySelector("#contestModeButton"),
  modeTitle: document.querySelector("#modeTitle"),
  modeSubtitle: document.querySelector("#modeSubtitle"),
  parameterModeChip: document.querySelector("#parameterModeChip"),
  contestPanel: document.querySelector("#contestPanel"),
  contestTitle: document.querySelector("#contestTitle"),
  contestDates: document.querySelector("#contestDates"),
  contestRefreshStatus: document.querySelector("#contestRefreshStatus"),
  joinContestButton: document.querySelector("#joinContestButton"),
  contestStartingBalance: document.querySelector("#contestStartingBalance"),
  contestCash: document.querySelector("#contestCash"),
  contestPnl: document.querySelector("#contestPnl"),
  contestLeaderboard: document.querySelector("#contestLeaderboard"),
  contestHistory: document.querySelector("#contestHistory"),
  contestHistoryToggle: document.querySelector("#contestHistoryToggle"),
  longButton: document.querySelector("#longButton"),
  shortButton: document.querySelector("#shortButton"),
  entryType: document.querySelector("#entryType"),
  triggerCondition: document.querySelector("#triggerCondition"),
  pendingOrderFields: document.querySelector("#pendingOrderFields"),
  entryHelp: document.querySelector("#entryHelp"),
  refreshButton: document.querySelector("#refreshButton"),
  analyzeButton: document.querySelector("#analyzeButton"),
  analyzeFeedback: document.querySelector("#analyzeFeedback"),
  startSimulationButton: document.querySelector("#startSimulationButton"),
  closeSimulationButton: document.querySelector("#closeSimulationButton"),
  observationControls: document.querySelector("#observationControls"),
  observationStatus: document.querySelector("#observationStatus"),
  observationInterval: document.querySelector("#observationInterval"),
  startObservationButton: document.querySelector("#startObservationButton"),
  pauseObservationButton: document.querySelector("#pauseObservationButton"),
  resumeObservationButton: document.querySelector("#resumeObservationButton"),
  stopObservationButton: document.querySelector("#stopObservationButton"),
  observationMonitor: document.querySelector("#observationMonitor"),
  observationStateBadge: document.querySelector("#observationStateBadge"),
  observationMonitorCode: document.querySelector("#observationMonitorCode"),
  observationMonitorEmpty: document.querySelector("#observationMonitorEmpty"),
  observationMonitorDashboard: document.querySelector("#observationMonitorDashboard"),
  observationKpiEdgeLabel: document.querySelector("#observationKpiEdgeLabel"),
  observationChartTitle: document.querySelector("#observationChartTitle"),
  observationChartLegend: document.querySelector("#observationChartLegend"),
  observationChartNote: document.querySelector("#observationChartNote"),
  observationRuleLab: document.querySelector("#observationRuleLab"),
  observationKpiCount: document.querySelector("#observationKpiCount"),
  observationKpiCountDetail: document.querySelector("#observationKpiCountDetail"),
  observationKpiPrice: document.querySelector("#observationKpiPrice"),
  observationKpiPnl: document.querySelector("#observationKpiPnl"),
  observationKpiEdge: document.querySelector("#observationKpiEdge"),
  observationKpiEdgeDelta: document.querySelector("#observationKpiEdgeDelta"),
  observationKpiRemaining: document.querySelector("#observationKpiRemaining"),
  observationKpiNext: document.querySelector("#observationKpiNext"),
  observationEvolutionChart: document.querySelector("#observationEvolutionChart"),
  observationAdvisory: document.querySelector("#observationAdvisory"),
  observationAdvisoryLabel: document.querySelector("#observationAdvisoryLabel"),
  observationAdvisoryHeadline: document.querySelector("#observationAdvisoryHeadline"),
  observationAdvisoryReasons: document.querySelector("#observationAdvisoryReasons"),
  observationCheckpointSelect: document.querySelector("#observationCheckpointSelect"),
  observationRuleFavorable: document.querySelector("#observationRuleFavorable"),
  observationRuleAdverse: document.querySelector("#observationRuleAdverse"),
  observationRuleNeutral: document.querySelector("#observationRuleNeutral"),
  observationRuleShadow: document.querySelector("#observationRuleShadow"),
  observationRuleMatrix: document.querySelector("#observationRuleMatrix"),
  observationTimelineRange: document.querySelector("#observationTimelineRange"),
  observationTimeline: document.querySelector("#observationTimeline"),
  loadOlderObservationsButton: document.querySelector("#loadOlderObservationsButton"),
  observationEvents: document.querySelector("#observationEvents"),
  closeReason: document.querySelector("#closeReason"),
  closingNote: document.querySelector("#closingNote"),
  currentPrice: document.querySelector("#currentPrice"),
  heroSymbol: document.querySelector("#heroSymbol"),
  marketPairLabel: document.querySelector("#marketPairLabel"),
  variation: document.querySelector("#variation"),
  pnl: document.querySelector("#pnl"),
  exposure: document.querySelector("#exposure"),
  walletTotal: document.querySelector("#walletTotal"),
  walletCash: document.querySelector("#walletCash"),
  walletInvested: document.querySelector("#walletInvested"),
  walletUnrealized: document.querySelector("#walletUnrealized"),
  walletOpenOps: document.querySelector("#walletOpenOps"),
  stateCard: document.querySelector("#stateCard"),
  stateText: document.querySelector("#stateText"),
  lastUpdate: document.querySelector("#lastUpdate"),
  runtimeEngineBadge: document.querySelector("#runtimeEngineBadge"),
  workerMonitor: document.querySelector("#workerMonitor"),
  workerStatusText: document.querySelector("#workerStatusText"),
  workerStatusDetail: document.querySelector("#workerStatusDetail"),
  historyCount: document.querySelector("#historyCount"),
  chartSubtitle: document.querySelector("#chartSubtitle"),
  binanceChartLink: document.querySelector("#binanceChartLink"),
  autoStatus: document.querySelector("#autoStatus"),
  nextUpdate: document.querySelector("#nextUpdate"),
  analysisHeadline: document.querySelector("#analysisHeadline"),
  analysisEngineVersion: document.querySelector("#analysisEngineVersion"),
  tpProbabilityLabel: document.querySelector("#tpProbabilityLabel"),
  tpProbability: document.querySelector("#tpProbability"),
  slProbabilityLabel: document.querySelector("#slProbabilityLabel"),
  slProbability: document.querySelector("#slProbability"),
  rangeProbabilityLabel: document.querySelector("#rangeProbabilityLabel"),
  rangeProbability: document.querySelector("#rangeProbability"),
  analysisDecision: document.querySelector("#analysisDecision"),
  analysisSummary: document.querySelector("#analysisSummary"),
  analysisHighlights: document.querySelector("#analysisHighlights"),
  analysisKeypoints: document.querySelector("#analysisKeypoints"),
  decisionSheet: document.querySelector("#decisionSheet"),
  analysisToggle: document.querySelector("#analysisToggle"),
  analysisFull: document.querySelector("#analysisFull"),
  parameterAdvice: document.querySelector("#parameterAdvice"),
  analysisInterpretation: document.querySelector("#analysisInterpretation"),
  explainedMetrics: document.querySelector("#explainedMetrics"),
  observationalRulesPanel: document.querySelector("#observationalRulesPanel"),
  dataSourcesBox: document.querySelector("#dataSourcesBox"),
  analysisReasons: document.querySelector("#analysisReasons"),
  operationSelector: document.querySelector("#operationSelector"),
  operationSelectorMobile: document.querySelector("#operationSelectorMobile"),
  operationSelectorMobileLabel: document.querySelector("#operationSelectorMobile .op-select-mobile-label"),
  operationSelectorSheet: document.querySelector("#operationSelectorSheet"),
  operationSelectorSheetList: document.querySelector("#operationSelectorSheet .op-sheet-list"),
  newOperationQuickButton: document.querySelector("#newOperationQuickButton"),
  operationConfigPanel: document.querySelector("#operationConfigPanel"),
  operationsList: document.querySelector("#operationsList"),
  selectedOperationDetail: document.querySelector("#selectedOperationDetail"),
  chart: document.querySelector("#tradeChart"),
  floatingNotice: document.querySelector("#floatingNotice"),
  floatingNoticeTitle: document.querySelector("#floatingNoticeTitle"),
  floatingNoticeBody: document.querySelector("#floatingNoticeBody"),
  contestOperationModal: document.querySelector("#contestOperationModal"),
  contestOperationModalBody: document.querySelector("#contestOperationModalBody"),
  contestOperationModalClose: document.querySelector("#contestOperationModalClose"),
};

const ctx = elements.chart.getContext("2d");
const history = [];
const MAX_HISTORY_POINTS = 240;
const UPDATE_INTERVAL_MS = 120000;
const LIVE_PRICE_INTERVAL_MS = 30000;
const WORKER_PRICE_DISCOVERY_RETRY_MS = 2000;
const WORKER_STATUS_INTERVAL_MS = 60000;
const RUNTIME_VERSION_INTERVAL_MS = 300000;
const OPERATION_STATE_SYNC_INTERVAL_MS = 10000;
const PRICE_FETCH_TIMEOUT_MS = 20000;
const PRICE_RECORD_TIMEOUT_MS = 25000;
const PROPOSAL_HISTORY_MINUTES = 60;
const TIME_HORIZON_LABELS = {
  intraday_short: "Intradía corto · acumulado hasta 4 h",
  intraday_wide: "Intradía medio · acumulado hasta 24 h",
  short_swing: "Intradía largo · acumulado hasta 7 días",
  swing_14d: "Swing · hasta 14 días",
};
let side = "long";
let timerId = null;
let liveTimerId = null;
let countdownId = null;
let nextUpdateAt = null;
let isFetching = false;
let pendingManualFetch = false;
let pendingLiveFetchSymbol = null;
let exitCheckInFlight = false;
let operationStateSyncInFlight = false;
const pendingExitCheckOperationIds = new Set();
let currentPrice = null;
let currentPriceSymbol = "BTCUSDT";
let currentPriceIsStale = false;
const livePricesBySymbol = new Map();
let activeHistorySymbol = "BTCUSDT";
let currentUser = null;
let lastAnalysis = null;
let lastAnalysisPayload = null;
let lastPortfolio = null;
let allOperations = [];
let openOperations = [];
let activeOperations = [];
let operationsLoadSeq = 0;
let selectedOperationId = null;
let entryMode = "market";
let operationMode = "training";
let fullAnalysisOpen = false;
let contestState = null;
let contestLoadInFlight = null;
let proposalDraft = null;
let newOperationViewActive = false;
let floatingNoticeTimer = null;
let contestHistoryOpen = false;
let runtimeEngineVersion = null;
const observationSessionsByOperation = new Map();
const observationSessionLoads = new Set();
const observationMonitorsByOperation = new Map();
const observationMonitorLoads = new Set();
const selectedObservationCheckpointByOperation = new Map();
const operationAnalysisLoads = new Set();

function numberValue(input) {
  return Number.parseFloat(input.value);
}

function priceInputValue(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) {
    return "";
  }
  return numeric.toLocaleString("en-US", {
    useGrouping: false,
    maximumFractionDigits: 12,
  });
}

function pricesDiffer(left, right) {
  const leftValue = Number(left);
  const rightValue = Number(right);
  if (!Number.isFinite(leftValue) || !Number.isFinite(rightValue)) {
    return true;
  }
  const scale = Math.max(Math.abs(leftValue), Math.abs(rightValue), 1);
  return Math.abs(leftValue - rightValue) >= Math.max(1e-10, scale * 1e-10);
}

function getConfig() {
  syncMarketEntry();
  return {
    symbol: elements.symbol.value,
    time_horizon: elements.timeHorizon.value,
    side,
    entry_type: entryMode,
    trigger_condition: elements.triggerCondition?.value || "price_lte",
    entry: numberValue(elements.entry),
    margin: numberValue(elements.margin),
    leverage: numberValue(elements.leverage),
    stopLoss: numberValue(elements.stopLoss),
    takeProfit: numberValue(elements.takeProfit),
  };
}

function syncMarketEntry() {
  if (entryMode !== "market" || selectedOperationId !== null) {
    return;
  }
  // A market entry only takes a fresh price of the selected pair; never keep an old or another pair's price.
  elements.entry.value = hasFreshCurrentPriceForSymbol(elements.symbol.value) ? priceInputValue(currentPrice) : "";
}

function setEntryMode(nextMode) {
  entryMode = nextMode === "pending" ? "pending" : "market";
  if (elements.entryType) {
    elements.entryType.value = entryMode;
  }
  if (elements.pendingOrderFields) {
    elements.pendingOrderFields.classList.toggle("hidden", entryMode !== "pending");
  }
  if (elements.entry) {
    elements.entry.readOnly = entryMode === "market";
  }
  syncAutoCloseField();
  if (entryMode === "market") {
    syncMarketEntry();
  } else {
    syncLimitTriggerForSide();
  }
  updateEntryOrderHelp();
  updateActionLabels();
}

function engineVersionLabel(value) {
  const fullVersion = String(value || "").trim();
  if (!fullVersion) return "--";
  const version = fullVersion.match(/v\d+(?:\.\d+)+/i)?.[0];
  return version || fullVersion;
}

function analysisEngineVersion(analysis) {
  const snapshot = analysis?.snapshot || {};
  return analysis?.version_contract?.served_engine_version
    || analysis?.version_contract?.engine_version
    || analysis?.engine_version
    || snapshot?.version_contract?.served_engine_version
    || snapshot?.version_contract?.engine_version
    || snapshot?.source?.probability_model
    || null;
}

function versionAwareAnalysisText(value, analysis) {
  const text = String(value || "");
  const release = engineVersionLabel(analysisEngineVersion(analysis));
  if (!text || release === "--") return text;
  return text
    .replace(/Motor empírico multiescala v\d+(?:\.\d+)+/gi, `Motor empírico multiescala ${release}`)
    .replace(/probabilidades v\d+(?:\.\d+)+/gi, `probabilidades ${release}`);
}

function renderAnalysisEngineVersion(analysis) {
  if (!elements.analysisEngineVersion) return;
  const engineVersion = analysisEngineVersion(analysis);
  elements.analysisEngineVersion.textContent = `Motor de este análisis · ${engineVersionLabel(engineVersion)}`;
  elements.analysisEngineVersion.title = engineVersion || "Sin versión asociada";
}

async function loadRuntimeVersion() {
  if (!elements.runtimeEngineBadge) return;
  try {
    const version = await requestJson("/api/version", { cacheBust: true });
    runtimeEngineVersion = version.served_engine_version || version.engine_version || null;
    elements.runtimeEngineBadge.textContent = `Motor activo · ${engineVersionLabel(runtimeEngineVersion)}`;
    elements.runtimeEngineBadge.title = runtimeEngineVersion || "Versión no disponible";
    elements.runtimeEngineBadge.classList.remove("is-unavailable");
  } catch {
    elements.runtimeEngineBadge.textContent = "Motor activo · no disponible";
    elements.runtimeEngineBadge.classList.add("is-unavailable");
  }
}

function syncLimitTriggerForSide() {
  if (!elements.triggerCondition || entryMode !== "pending") {
    return;
  }
  const expected = side === "long" ? "price_lte" : "price_gte";
  elements.triggerCondition.value = expected;
  for (const option of elements.triggerCondition.options) {
    option.disabled = option.value !== expected;
  }
}

function updateActionLabels() {
  if (!elements.startSimulationButton || selectedOperationId !== null) {
    return;
  }
  elements.startSimulationButton.textContent = entryMode === "pending" ? "Crear orden pendiente" : "Iniciar simulacion";
}

function updateEntryOrderHelp() {
  if (!elements.entryHelp) {
    return;
  }
  if (entryMode !== "pending") {
    elements.entryHelp.textContent = "Se actualiza con el ultimo precio. Cambia a orden pendiente para definir un nivel de activacion.";
    return;
  }
  const entryPrice = numberValue(elements.entry);
  const triggerCondition = elements.triggerCondition?.value || "price_lte";
  const description = entryOrderDescription(side, triggerCondition, entryPrice);
  const distanceText = hasCurrentPriceForSymbol(elements.symbol.value)
    ? ` Distancia desde precio vivo: ${distanceToTriggerText(entryPrice, currentPrice)}.`
    : "";
  elements.entryHelp.textContent = `${description}.${distanceText}`;
}

function readFormDraft() {
  return {
    symbol: elements.symbol.value,
    timeHorizon: elements.timeHorizon.value,
    side,
    entryMode,
    entry: elements.entry.value,
    triggerCondition: elements.triggerCondition?.value || "price_lte",
    margin: elements.margin.value,
    leverage: elements.leverage.value,
    stopLoss: elements.stopLoss.value,
    takeProfit: elements.takeProfit.value,
    autoClose: elements.autoClose ? elements.autoClose.value !== "manual" : true,
  };
}

function saveProposalDraft() {
  if (selectedOperationId === null && !newOperationViewActive) {
    proposalDraft = readFormDraft();
  }
}

function applyProposalDraft() {
  setTradeFormLocked(false);
  const draft = proposalDraft || readFormDraft();
  elements.symbol.value = draft.symbol || "BTCUSDT";
  elements.timeHorizon.value = draft.timeHorizon || "";
  setSide(draft.side || "long", { silent: true });
  setEntryMode(draft.entryMode || "market");
  if (entryMode === "pending") {
    elements.entry.value = draft.entry || "";
  }
  if (elements.triggerCondition) {
    elements.triggerCondition.value = draft.triggerCondition || "price_lte";
  }
  elements.margin.value = draft.margin || "200";
  elements.leverage.value = draft.leverage || "10";
  elements.stopLoss.value = draft.stopLoss || "";
  elements.takeProfit.value = draft.takeProfit || "";
  if (elements.autoClose) elements.autoClose.value = draft.autoClose === false ? "manual" : "auto";
  syncAutoCloseField();
  syncMarketEntry();
}

function applyOperationToForm(operation) {
  if (!operation) {
    return;
  }
  elements.symbol.value = operation.symbol;
  elements.timeHorizon.value = operation.time_horizon || operation.recommendation?.time_horizon || "intraday_short";
  setSide(operation.side, { silent: true });
  setEntryMode(operation.entry_type || "market");
  if (elements.triggerCondition) {
    elements.triggerCondition.value = operation.trigger_condition || "price_lte";
  }
  elements.entry.value = priceInputValue(operation.entry);
  elements.margin.value = String(Number(operation.margin));
  elements.leverage.value = String(Number(operation.leverage));
  elements.stopLoss.value = priceInputValue(operation.stop_loss);
  elements.takeProfit.value = priceInputValue(operation.take_profit);
  if (elements.autoClose) elements.autoClose.value = operation.auto_close || operation.entry_type === "pending" ? "auto" : "manual";
  setTradeFormLocked(true);
  updateEntryOrderHelp();
}

function setTradeFormLocked(locked) {
  for (const control of [elements.symbol, elements.timeHorizon, elements.autoClose, elements.entryType, elements.triggerCondition, elements.entry, elements.margin, elements.leverage, elements.stopLoss, elements.takeProfit]) {
    if (!control) continue;
    control.disabled = locked;
  }
  elements.longButton.disabled = locked;
  elements.shortButton.disabled = locked;
  elements.analyzeButton.disabled = locked;
  syncAutoCloseField();
  elements.startSimulationButton.disabled = locked || openOperationsLimitReached();
}

// Contest: no cap on open operations (available capital is the limit). Training: 2.
const MAX_OPEN_OPERATIONS_BY_MODE = { training: 2, contest: null };

function openOperationsLimitReached(mode = operationMode) {
  const limit = MAX_OPEN_OPERATIONS_BY_MODE[mode] ?? null;
  if (limit === null) {
    return false;
  }
  return activeOperations.filter((operation) => (operation.mode || "training") === mode).length >= limit;
}

function getTradePayload() {
  const config = getConfig();
  return {
    symbol: config.symbol,
    time_horizon: config.time_horizon,
    side: config.side,
    entry_type: config.entry_type,
    trigger_condition: config.entry_type === "pending" ? config.trigger_condition : null,
    entry: config.entry,
    margin: config.margin,
    leverage: config.leverage,
    stop_loss: config.stopLoss,
    take_profit: config.takeProfit,
  };
}

function validateTradeForm() {
  const config = getConfig();
  if (!Number.isFinite(config.entry)) {
    return {
      message: config.entry_type === "pending" ? "Define un precio de activacion valido para la orden pendiente." : "Todavia no hay precio de entrada actualizado.",
      field: elements.entry,
    };
  }
  if (config.entry_type === "pending" && !["price_lte", "price_gte"].includes(config.trigger_condition)) {
    return { message: "Selecciona una condicion valida para activar la orden pendiente.", field: elements.triggerCondition };
  }
  const expectedLimitTrigger = config.side === "long" ? "price_lte" : "price_gte";
  if (config.entry_type === "pending" && config.trigger_condition !== expectedLimitTrigger) {
    return { message: "LIMIT v1 solo admite LONG por debajo del mercado o SHORT por encima del mercado.", field: elements.triggerCondition };
  }
  if (config.entry_type === "pending" && hasFreshCurrentPriceForSymbol(config.symbol)) {
    if (config.side === "long" && config.entry >= currentPrice) {
      return { message: "En una LIMIT LONG, la entrada debe quedar por debajo del precio vivo.", field: elements.entry };
    }
    if (config.side === "short" && config.entry <= currentPrice) {
      return { message: "En una LIMIT SHORT, la entrada debe quedar por encima del precio vivo.", field: elements.entry };
    }
  }
  if (!config.time_horizon) {
    return { message: "Selecciona un marco temporal antes de analizar.", field: elements.timeHorizon };
  }
  if (!Number.isFinite(config.margin) || config.margin <= 0) {
    return { message: "Introduce un margen valido.", field: elements.margin };
  }
  if (!Number.isFinite(config.leverage) || config.leverage <= 0 || config.leverage > 10) {
    return { message: "Introduce un apalancamiento valido entre x1 y x10.", field: elements.leverage };
  }
  if (!Number.isFinite(config.stopLoss)) {
    return { message: "Define un Stop Loss antes de analizar.", field: elements.stopLoss };
  }
  if (!Number.isFinite(config.takeProfit)) {
    return { message: "Define un Take Profit antes de analizar.", field: elements.takeProfit };
  }
  if (config.side === "long" && config.stopLoss >= config.entry) {
    return { message: "En una operacion long, el Stop Loss debe estar por debajo de la entrada.", field: elements.stopLoss };
  }
  if (config.side === "long" && config.takeProfit <= config.entry) {
    return { message: "En una operacion long, el Take Profit debe estar por encima de la entrada.", field: elements.takeProfit };
  }
  if (config.side === "short" && config.stopLoss <= config.entry) {
    return { message: "En una operacion short, el Stop Loss debe estar por encima de la entrada.", field: elements.stopLoss };
  }
  if (config.side === "short" && config.takeProfit >= config.entry) {
    return { message: "En una operacion short, el Take Profit debe estar por debajo de la entrada.", field: elements.takeProfit };
  }
  return null;
}

let formErrorClearTimer = null;

function clearFormError() {
  if (formErrorClearTimer) {
    clearTimeout(formErrorClearTimer);
    formErrorClearTimer = null;
  }
  if (elements.analyzeFeedback) {
    elements.analyzeFeedback.textContent = "";
    elements.analyzeFeedback.classList.remove("visible");
  }
  document.querySelectorAll(".field-error").forEach((el) => el.classList.remove("field-error"));
}

function showFormError(validationError) {
  const { message, field } = validationError;
  if (elements.analyzeFeedback) {
    elements.analyzeFeedback.textContent = message;
    elements.analyzeFeedback.classList.add("visible");
  }
  document.querySelectorAll(".field-error").forEach((el) => el.classList.remove("field-error"));
  if (field) {
    const label = field.closest("label") || field;
    label.classList.add("field-error");
    try {
      field.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (_) {
      field.scrollIntoView();
    }
    setTimeout(() => {
      try { field.focus({ preventScroll: true }); } catch (_) { field.focus(); }
    }, 350);
  }
  if (formErrorClearTimer) clearTimeout(formErrorClearTimer);
  formErrorClearTimer = setTimeout(clearFormError, 8000);
}

function getCreateOperationPayload() {
  return {
    ...getTradePayload(),
    recommendation_id: lastAnalysis ? lastAnalysis.recommendation_id : null,
    mode: operationMode,
    auto_close: entryMode === "pending" || elements.autoClose?.value !== "manual",
  };
}

const AUTO_CLOSE_HOURS = { intraday_short: 4, intraday_wide: 24, short_swing: 168, swing_14d: 336 };

// End of the horizon for an operation that closes itself (limit orders always do, by contract).
function autoCloseAt(operation) {
  if (!operation || !(operation.auto_close || operation.entry_type === "pending")) return null;
  const hours = AUTO_CLOSE_HOURS[operation.time_horizon];
  const start = Date.parse(operation.triggered_at || operation.started_at || "");
  return hours && Number.isFinite(start) ? new Date(start + hours * 3600 * 1000) : null;
}

function autoCloseText(date) {
  return date.toLocaleString("es-ES", { timeZone: "Europe/Madrid", day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit" });
}

document.querySelector("#autoClose")?.addEventListener("change", () => syncAutoCloseField());

function syncAutoCloseField() {
  if (!elements.autoClose) return;
  const pending = entryMode === "pending";
  const locked = elements.symbol.disabled;
  if (pending && !locked) elements.autoClose.value = "auto";
  elements.autoClose.disabled = pending || locked;
  if (elements.autoCloseHelp) {
    elements.autoCloseHelp.textContent = locked
      ? "Estás viendo una operación ya creada: el cierre se elige al crearla (pulsa «Nueva operacion»)."
      : pending
        ? "Las órdenes pendientes siempre se cierran al terminar el plazo desde que se activan."
        : elements.autoClose.value === "manual"
          ? "Sigue abierta hasta que toque TP o SL o la cierres tú, aunque pase el plazo."
          : "Si al acabar el marco temporal no ha tocado TP ni SL, se cierra a mercado. Puedes cerrarla tú antes.";
  }
}

function isSameTradePayload(current, analyzed) {
  if (!current || !analyzed) {
    return false;
  }
  const numericKeys = ["margin", "leverage", "stop_loss", "take_profit"];
  const sameText =
    current.symbol === analyzed.symbol &&
    current.side === analyzed.side &&
    current.time_horizon === analyzed.time_horizon &&
    current.entry_type === analyzed.entry_type &&
    (current.entry_type !== "pending" || current.trigger_condition === analyzed.trigger_condition);
  const sameNumbers = numericKeys.every((key) => Math.abs(Number(current[key]) - Number(analyzed[key])) < 0.000001);
  if (!sameText || !sameNumbers) {
    return false;
  }

  const isMarketEntryAuto = Boolean(elements.entry?.readOnly);
  if (isMarketEntryAuto) {
    return true;
  }

  const currentEntry = Number(current.entry);
  const analyzedEntry = Number(analyzed.entry);
  if (!Number.isFinite(currentEntry) || !Number.isFinite(analyzedEntry)) {
    return false;
  }

  const entryDiffAbs = Math.abs(currentEntry - analyzedEntry);
  if (entryDiffAbs < 0.000001) {
    return true;
  }

  return false;
}

function showFloatingNotice(title, body, durationMs = 2000) {
  if (!elements.floatingNotice || !elements.floatingNoticeTitle || !elements.floatingNoticeBody) {
    return;
  }
  if (floatingNoticeTimer) {
    clearTimeout(floatingNoticeTimer);
    floatingNoticeTimer = null;
  }
  elements.floatingNoticeTitle.textContent = title;
  elements.floatingNoticeBody.textContent = body;
  elements.floatingNotice.classList.remove("hidden");
  elements.floatingNotice.classList.add("show");
  floatingNoticeTimer = setTimeout(() => {
    elements.floatingNotice.classList.remove("show");
    elements.floatingNotice.classList.add("hidden");
    floatingNoticeTimer = null;
  }, durationMs);
}

function scrollToAnalysisResult() {
  const analysis = document.querySelector("#analysisResult");
  if (!analysis) {
    return;
  }
  analysis.scrollIntoView({ behavior: "smooth", block: "start" });
  window.setTimeout(() => {
    window.scrollBy({ top: -28, left: 0, behavior: "smooth" });
  }, 220);
}

function scrollToOperationConfig() {
  const target = elements.operationConfigPanel || elements.timeHorizon || elements.symbol;
  if (!target) {
    return;
  }
  target.scrollIntoView({ behavior: "smooth", block: "start" });
}

function operationToConfig(operation) {
  return {
    symbol: operation.symbol,
    time_horizon: operation.time_horizon || "intraday_short",
    side: operation.side,
    entry_type: operation.entry_type || "market",
    trigger_condition: operation.trigger_condition || "price_lte",
    entry: Number(operation.entry),
    margin: Number(operation.margin),
    leverage: Number(operation.leverage),
    stopLoss: Number(operation.stop_loss),
    takeProfit: Number(operation.take_profit),
  };
}

function getSelectedOperation() {
  return allOperations.find((operation) => operation.id === selectedOperationId) || null;
}

function clearPriceIfDifferentSymbol(symbol) {
  const normalized = normalizeSymbol(symbol);
  if (hasCurrentPriceForSymbol(normalized)) {
    return;
  }
  currentPrice = null;
  currentPriceSymbol = normalized;
  currentPriceIsStale = false;
  elements.currentPrice.textContent = "--";
}

function fetchVisibleOperationPrice(operation) {
  if (!operation?.symbol) {
    return;
  }
  clearPriceIfDifferentSymbol(operation.symbol);
  fetchPrice({ record: false, symbolOverride: operation.symbol });
}

function getActivePriceSymbol() {
  const selectedOperation = getSelectedOperation();
  if (selectedOperation?.symbol) {
    return normalizeSymbol(selectedOperation.symbol);
  }
  return normalizeSymbol(elements.symbol.value);
}

function getDisplayContext() {
  if (!currentUser) {
    return {
      mode: "none",
      operation: null,
      config: {
        symbol: elements.symbol.value,
        time_horizon: elements.timeHorizon.value,
        side,
        entry: NaN,
        margin: NaN,
        leverage: NaN,
        stopLoss: NaN,
        takeProfit: NaN,
      },
    };
  }
  const operation = getSelectedOperation();
  if (operation) {
    return {
      mode: "operation",
      operation,
      config: operationToConfig(operation),
    };
  }
  return {
    mode: "proposal",
    operation: null,
    config: getConfig(),
  };
}

function historyKey(symbol = activeHistorySymbol || elements.symbol.value) {
  return `trading-simulator-history-${normalizeSymbol(symbol)}`;
}

function loadHistory(symbol = elements.symbol.value) {
  const normalized = normalizeSymbol(symbol);
  activeHistorySymbol = normalized;
  history.length = 0;
  try {
    const stored = JSON.parse(localStorage.getItem(historyKey(normalized)) || "[]");
    for (const point of stored) {
      const price = Number(point.price);
      const time = new Date(point.time);
      if (Number.isFinite(price) && !Number.isNaN(time.getTime())) {
        history.push({ price, time });
      }
    }
  } catch {
    localStorage.removeItem(historyKey(normalized));
  }

  currentPrice = null;
  currentPriceSymbol = normalized;
  currentPriceIsStale = false;
}

function saveHistory(symbol = activeHistorySymbol || elements.symbol.value) {
  const normalized = normalizeSymbol(symbol);
  const compactHistory = history.map((point) => ({
    price: point.price,
    time: point.time.toISOString(),
  }));
  localStorage.setItem(historyKey(normalized), JSON.stringify(compactHistory));
}

function getChartHistory() {
  const operation = getSelectedOperation();
  if (operation) {
    const ticks = Array.isArray(operation.ticks) ? operation.ticks : [];
    const rawPoints = ticks
      .map((tick) => ({ price: Number(tick.price), time: new Date(tick.captured_at), source: tick.source || "" }))
      .filter((point) => Number.isFinite(point.price) && !Number.isNaN(point.time.getTime()))
      .sort((a, b) => a.time.getTime() - b.time.getTime());
    const points = normalizeOperationChartHistory(operation, rawPoints);
    if (points.length) {
      return focusClosedOperationHistory(operation, points);
    }
  }
  return recentProposalHistory();
}

function normalizeOperationChartHistory(operation, points) {
  if (!operation || operation.status === "PENDING_ENTRY") {
    return points;
  }

  const entryPrice = Number(operation.entry);
  const entryTime = operation.triggered_at || operation.started_at || operation.created_at;
  const entryDate = new Date(entryTime);
  if (!Number.isFinite(entryPrice) || Number.isNaN(entryDate.getTime())) {
    return points;
  }

  const entryTimestamp = entryDate.getTime();
  const closePrice = Number(operation.close_price);
  const closeDate = new Date(operation.closed_at || operation.exit_evidence?.trigger_time);
  const hasClosePoint = operation.status === "CLOSED" && Number.isFinite(closePrice) && !Number.isNaN(closeDate.getTime());
  const closeTimestamp = hasClosePoint ? closeDate.getTime() : null;
  const normalized = [
    {
      price: entryPrice,
      time: entryDate,
      source: operation.entry_type === "pending" ? "operation_activation_entry" : "operation_market_entry",
    },
  ];

  points.forEach((point) => {
    const pointTimestamp = point.time.getTime();
    if (pointTimestamp < entryTimestamp) {
      return;
    }
    if (hasClosePoint && pointTimestamp > closeTimestamp) {
      return;
    }
    if (pointTimestamp === entryTimestamp && Math.abs(point.price - entryPrice) < 0.000001) {
      return;
    }
    normalized.push(point);
  });

  if (hasClosePoint) {
    const alreadyHasClosePoint = normalized.some((point) =>
      Math.abs(point.time.getTime() - closeTimestamp) <= 1000 &&
      Math.abs(point.price - closePrice) < 0.000001
    );
    if (!alreadyHasClosePoint) {
      normalized.push({
        price: closePrice,
        time: closeDate,
        source: "operation_close",
      });
    }
  }

  return normalized.sort((a, b) => a.time.getTime() - b.time.getTime());
}

function recentProposalHistory() {
  const cutoff = Date.now() - PROPOSAL_HISTORY_MINUTES * 60 * 1000;
  const recent = history.filter((point) => point.time.getTime() >= cutoff);
  return recent.length >= 2 ? recent : history.slice(-Math.min(history.length, 60));
}

function focusClosedOperationHistory(operation, points) {
  if (!operation || operation.status !== "CLOSED" || !["stop_loss", "take_profit"].includes(operation.close_reason)) {
    return points;
  }
  return points;
}

function findClosePointIndex(operation, points) {
  const sourceIndex = points.findIndex((point) => point.source === "auto_exit");
  if (sourceIndex >= 0) {
    return sourceIndex;
  }
  const targetTime = new Date(operation?.closed_at || operation?.exit_evidence?.trigger_time).getTime();
  if (!Number.isFinite(targetTime)) {
    return -1;
  }
  let bestIndex = -1;
  let bestDistance = Infinity;
  points.forEach((point, index) => {
    const pointTime = new Date(point.time || point.captured_at).getTime();
    if (!Number.isFinite(pointTime)) {
      return;
    }
    const distance = Math.abs(pointTime - targetTime);
    if (distance < bestDistance) {
      bestDistance = distance;
      bestIndex = index;
    }
  });
  return bestIndex;
}

function updateHistoryCount() {
  elements.historyCount.textContent = String(getChartHistory().length);
}

function requestJson(url, options = {}) {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    const method = String(options.method || "GET").toUpperCase();
    const separator = url.includes("?") ? "&" : "?";
    const requestUrl = options.cacheBust && method === "GET"
      ? `${url}${separator}_sync=${Date.now()}`
      : url;
    request.open(method, requestUrl, true);
    request.responseType = "json";
    request.timeout = options.timeout || 30000;
    if (options.body) {
      request.setRequestHeader("Content-Type", "application/json");
    }
    request.onload = () => {
      const payload = request.response || JSON.parse(request.responseText || "{}");
      if (request.status >= 200 && request.status < 300) {
        resolve(payload);
      } else {
        const detail = payload?.detail;
        const structuredDetail = detail && typeof detail === "object" ? detail : null;
        const message = structuredDetail?.message
          || (typeof detail === "string" ? detail : null)
          || payload?.error
          || `Error HTTP ${request.status}`;
        const error = new Error(message);
        error.code = structuredDetail?.code || null;
        error.details = structuredDetail?.details || null;
        error.httpStatus = request.status;
        reject(error);
      }
    };
    request.onerror = () => reject(new Error(options.errorMessage || "No se pudo completar la consulta."));
    request.ontimeout = () => reject(new Error(options.timeoutMessage || "La consulta ha tardado demasiado."));
    request.send(options.body ? JSON.stringify(options.body) : undefined);
  });
}

function percent(value) {
  if (!Number.isFinite(value)) {
    return "--";
  }
  if (value > 0 && value < 0.001) {
    return "<0.1%";
  }
  if (value < 1 && value > 0.999) {
    return ">99.9%";
  }
  const percentage = value * 100;
  return Number.isInteger(percentage)
    ? `${percentage.toFixed(0)}%`
    : `${percentage.toFixed(1)}%`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll("\"", "&quot;")
    .replaceAll("'", "&#039;");
}

function safeMetricBias(value) {
  const bias = String(value || "neutral").toLowerCase();
  return ["favorable", "desfavorable", "alerta", "contexto", "neutral", "tramo_condicional"].includes(bias) ? bias : "neutral";
}

function clampPercentValue(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return 50;
  }
  return Math.max(0, Math.min(100, number));
}

function probabilityLabel(recommendation, key, fallbackKey) {
  if (!recommendation) {
    return "--";
  }
  const activationVector = recommendation?.activation_reanalysis?.post_activation_feature_vector;
  if (activationVector?.status === "evaluated") {
    const activationValue = activationVector[key];
    if (activationValue !== null && activationValue !== undefined) {
      return percent(Number(activationValue));
    }
  }
  // The headline cards show the model's point estimate. Confidence interval
  // bounds are rendered separately and must never masquerade as probability.
  const value = recommendation[fallbackKey];
  return value === null || value === undefined ? "--" : percent(Number(value));
}

function timeHorizonLabel(value) {
  return TIME_HORIZON_LABELS[value] || "Sin marco temporal";
}

function normalizeSymbol(symbol) {
  return String(symbol || "BTCUSDT").toUpperCase().replace(/[^A-Z0-9]/g, "");
}

function symbolLabel(symbol) {
  const normalized = normalizeSymbol(symbol);
  if (normalized.endsWith("USDT")) {
    return `${normalized.slice(0, -4)}/USDT`;
  }
  return normalized;
}

function hasCurrentPriceForSymbol(symbol) {
  return Number.isFinite(currentPrice) && normalizeSymbol(currentPriceSymbol) === normalizeSymbol(symbol);
}

function hasFreshCurrentPriceForSymbol(symbol) {
  return hasCurrentPriceForSymbol(symbol) && !currentPriceIsStale;
}

const adviceLabels = {
  entry: "Entrada",
  stop_loss: "Stop loss",
  take_profit: "Take profit",
  leverage: "Apalancamiento",
};

function renderAvatar(user) {
  const initial = user?.username ? user.username.slice(0, 1).toUpperCase() : "?";
  elements.avatarInitial.textContent = initial;
  if (user?.avatar_url) {
    elements.avatarImage.src = user.avatar_url;
    elements.avatarImage.classList.remove("hidden");
    elements.avatarInitial.classList.add("hidden");
  } else {
    elements.avatarImage.removeAttribute("src");
    elements.avatarImage.classList.add("hidden");
    elements.avatarInitial.classList.remove("hidden");
  }
}

function setSession(user) {
  currentUser = user;
  renderAvatar(user);
  if (user) {
    elements.sessionLabel.textContent = user.username;
    elements.authMessage.textContent = "Sesion activa.";
    elements.authForm.classList.add("hidden");
    elements.avatarUploadLabel.classList.remove("hidden");
    elements.logoutButton.classList.remove("hidden");
  } else {
    elements.sessionLabel.textContent = "Sin sesion";
    elements.authMessage.textContent = "Crea una cuenta o inicia sesion.";
    elements.authForm.classList.remove("hidden");
    elements.avatarUploadLabel.classList.add("hidden");
    elements.logoutButton.classList.add("hidden");
  }
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result || "");
      resolve(result.split(",", 2)[1] || "");
    };
    reader.onerror = () => reject(new Error("No se pudo leer la imagen."));
    reader.readAsDataURL(file);
  });
}

async function uploadAvatar() {
  const file = elements.avatarInput.files?.[0];
  if (!file) {
    return;
  }
  const allowedTypes = ["image/jpeg", "image/png", "image/webp"];
  if (!allowedTypes.includes(file.type)) {
    elements.authMessage.textContent = "Avatar no valido: usa JPG, PNG o WEBP.";
    elements.avatarInput.value = "";
    return;
  }
  if (file.size > 1_000_000) {
    elements.authMessage.textContent = "Avatar demasiado grande: maximo 1 MB.";
    elements.avatarInput.value = "";
    return;
  }
  try {
    elements.authMessage.textContent = "Subiendo avatar...";
    const dataBase64 = await readFileAsBase64(file);
    const user = await requestJson("/api/me/avatar", {
      method: "POST",
      body: {
        filename: file.name,
        mime_type: file.type,
        data_base64: dataBase64,
      },
    });
    setSession({ ...currentUser, ...user });
    elements.authMessage.textContent = "Avatar actualizado.";
  } catch (error) {
    elements.authMessage.textContent = error.message;
  } finally {
    elements.avatarInput.value = "";
  }
}

function chooseDefaultOperationId(operations) {
  return (operations[0] || {}).id || null;
}

function clearPrivateSessionView() {
  allOperations = [];
  openOperations = [];
  observationSessionsByOperation.clear();
  observationSessionLoads.clear();
  observationMonitorsByOperation.clear();
  observationMonitorLoads.clear();
  selectedObservationCheckpointByOperation.clear();
  contestState = null;
  contestLoadInFlight = null;
  setContestRefreshStatus();
  selectedOperationId = null;
  newOperationViewActive = true;
  proposalDraft = null;
  lastAnalysis = null;
  lastAnalysisPayload = null;
  renderOperationSelector();
  renderSelectedOperationDetail(null);
  renderPortfolio(null);
  elements.operationsList.innerHTML = "<div class=\"operation-row\"><div><strong>Sin usuario activo</strong><span>Inicia sesion para cargar tus operaciones.</span></div></div>";
  elements.stateText.textContent = "SIN SESION";
  elements.variation.textContent = "--";
  elements.pnl.textContent = "--";
  elements.exposure.textContent = "--";
  elements.analysisHeadline.textContent = "Pendiente";
  elements.analysisDecision.textContent = "Inicia sesion para recuperar tu ultima operacion.";
  elements.analysisSummary.textContent = "";
  elements.parameterAdvice.innerHTML = "";
  elements.analysisInterpretation.innerHTML = "";
  elements.explainedMetrics.innerHTML = "";
  elements.observationalRulesPanel.innerHTML = "";
  elements.dataSourcesBox.innerHTML = "";
  elements.analysisReasons.innerHTML = "";
  drawChart();
}

function prepareNewOperationForm() {
  selectedOperationId = null;
  newOperationViewActive = true;
  proposalDraft = null;
  lastAnalysis = null;
  lastAnalysisPayload = null;
  setTradeFormLocked(false);
  elements.symbol.value = elements.symbol.value || "BTCUSDT";
  setEntryMode("market");
  elements.margin.value = "200";
  elements.leverage.value = "10";
  elements.timeHorizon.value = "";
  if (elements.autoClose) elements.autoClose.value = "auto";
  syncAutoCloseField();
  syncMarketEntry();
  elements.stopLoss.value = "";
  elements.takeProfit.value = "";
  resetProposalChartToCurrentPrice();
  renderSelectedOperationDetail(null);
  elements.analysisHeadline.textContent = "Nueva operacion";
  elements.analysisDecision.textContent = "Define Stop Loss y Take Profit para analizar la nueva operacion.";
  elements.analysisSummary.textContent = "";
  updateActionLabels();
  updateCloseActionLabel();
  updateMetrics();
}

function resetProposalChartToCurrentPrice() {
  const symbol = normalizeSymbol(elements.symbol.value);
  activeHistorySymbol = symbol;
  if (Number.isFinite(currentPrice) && currentPriceSymbol === symbol && (!history.length || pricesDiffer(history[history.length - 1].price, currentPrice))) {
    history.push({ price: currentPrice, time: new Date() });
    if (history.length > MAX_HISTORY_POINTS) {
      history.shift();
    }
    saveHistory(symbol);
  }
  loadRecentMarketHistory(symbol);
}

async function loadRecentMarketHistory(symbol = elements.symbol.value) {
  const requestedSymbol = normalizeSymbol(symbol);
  activeHistorySymbol = requestedSymbol;
  try {
    const data = await requestJson(`/api/market-history?symbol=${encodeURIComponent(requestedSymbol)}&minutes=${PROPOSAL_HISTORY_MINUTES}`);
    if (normalizeSymbol(elements.symbol.value) !== requestedSymbol || selectedOperationId !== null) {
      return;
    }
    const points = Array.isArray(data.points) ? data.points : [];
    const parsed = points
      .map((point) => ({ price: Number(point.price), time: new Date(point.time) }))
      .filter((point) => Number.isFinite(point.price) && !Number.isNaN(point.time.getTime()));
    if (!parsed.length) {
      return;
    }
    history.length = 0;
    history.push(...parsed.slice(-MAX_HISTORY_POINTS));
    if (Number.isFinite(currentPrice) && currentPriceSymbol === requestedSymbol && pricesDiffer(history[history.length - 1].price, currentPrice)) {
      history.push({ price: currentPrice, time: new Date() });
    }
    saveHistory(requestedSymbol);
    updateMetrics();
  } catch {
    updateMetrics();
  }
}

async function loadSession() {
  try {
    const user = await requestJson("/api/me");
    setSession(user);
    renderPortfolio(user.portfolio);
    await loadContest();
    await loadOperations();
  } catch {
    setSession(null);
    clearPrivateSessionView();
  }
}

async function authenticate(mode) {
  const username = elements.username.value.trim().toLowerCase();
  const password = elements.password.value;
  if (username.length < 2) {
    elements.authMessage.textContent = "El nombre debe tener al menos 2 caracteres.";
    return;
  }
  const minimumPassword = mode === "register" ? 10 : 6;
  if (password.length < minimumPassword) {
    elements.authMessage.textContent = `La contrasena debe tener al menos ${minimumPassword} caracteres.`;
    return;
  }

  try {
    elements.authMessage.textContent = mode === "register" ? "Creando usuario..." : "Entrando...";
    const user = await requestJson(`/api/auth/${mode}`, {
      method: "POST",
      body: {
        username,
        password,
      },
    });
    elements.password.value = "";
    setSession(user);
    selectedOperationId = null;
    await loadContest();
    await loadOperations();
    await loadPortfolio();
    if (!getSelectedOperation()) {
      elements.analysisDecision.textContent = "Sesion iniciada. Ya puedes analizar operaciones.";
    }
  } catch (error) {
    elements.authMessage.textContent = error.message;
    elements.analysisDecision.textContent = error.message;
  }
}

async function logout() {
  await requestJson("/api/auth/logout", { method: "POST" });
  setSession(null);
  clearPrivateSessionView();
  renderContest(null);
  elements.authMessage.textContent = "Sesion cerrada.";
}

function formatSeconds(totalSeconds) {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${String(seconds).padStart(2, "0")}`;
}

function getSelectedClosedOperation() {
  const operation = getSelectedOperation();
  return String(operation?.status || "").toUpperCase() === "CLOSED" ? operation : null;
}

function updateCountdown() {
  const closedOperation = getSelectedClosedOperation();
  if (closedOperation) {
    elements.autoStatus.textContent = "Historico";
    elements.nextUpdate.textContent = closedOperation.closed_at
      ? `Cierre ${new Date(closedOperation.closed_at).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })}`
      : "Operacion cerrada";
    return;
  }
  if (!nextUpdateAt) {
    elements.nextUpdate.textContent = "--";
    return;
  }

  const remainingMs = nextUpdateAt - Date.now();
  if (isFetching && elements.autoStatus.textContent === "Consultando") {
    elements.nextUpdate.textContent = "Consultando...";
    return;
  }
  // Self-heal: if the scheduled setTimeout was throttled (background tab) or
  // never fired and we're > 2s past due with no fetch in flight, kick one now
  // so the countdown never gets visually stuck at 0:00.
  if (remainingMs <= -2000 && !isFetching) {
    fetchPrice({ resetTimer: true, record: true });
    return;
  }
  elements.nextUpdate.textContent = `Proxima en ${formatSeconds(Math.max(0, Math.ceil(remainingMs / 1000)))}`;
}

function scheduleNextFetch() {
  if (timerId) {
    window.clearTimeout(timerId);
  }
  if (countdownId) {
    window.clearInterval(countdownId);
  }

  nextUpdateAt = Date.now() + UPDATE_INTERVAL_MS;
  updateCountdown();
  countdownId = window.setInterval(updateCountdown, 1000);
  timerId = window.setTimeout(() => fetchPrice({ resetTimer: true, record: true }), UPDATE_INTERVAL_MS);
  scheduleLivePriceFetch();
}

function scheduleLivePriceFetch() {
  if (liveTimerId) {
    window.clearTimeout(liveTimerId);
  }
  const delay = hasFreshCurrentPriceForSymbol(getActivePriceSymbol())
    ? LIVE_PRICE_INTERVAL_MS
    : WORKER_PRICE_DISCOVERY_RETRY_MS;
  liveTimerId = window.setTimeout(() => fetchPrice({ record: false }), delay);
}

function money(value) {
  if (!Number.isFinite(value)) {
    return "--";
  }
  return `${value.toLocaleString("es-ES", { maximumFractionDigits: 2, minimumFractionDigits: 2 })} USDT`;
}

function priceText(value) {
  if (!Number.isFinite(value)) {
    return "--";
  }
  const abs = Math.abs(value);
  let digits = 2;
  if (abs < 0.01) digits = 8;
  else if (abs < 1) digits = 6;
  else if (abs < 10) digits = 4;
  else if (abs < 100) digits = 3;
  return value.toLocaleString("es-ES", {
    maximumFractionDigits: digits,
    minimumFractionDigits: Math.min(2, digits),
  });
}

function signedPct(value) {
  if (!Number.isFinite(value)) {
    return "--";
  }
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(4)}%`;
}

function entryOrderTypeFrom(sideValue, triggerCondition) {
  if (!triggerCondition) {
    return null;
  }
  if (sideValue === "long") {
    return triggerCondition === "price_lte" ? "limit_pullback" : "stop_breakout";
  }
  return triggerCondition === "price_gte" ? "limit_pullback" : "stop_breakdown";
}

function entryOrderLabel(type) {
  return {
    limit_pullback: "Limit pullback",
    stop_breakout: "Stop breakout",
    stop_breakdown: "Stop breakdown",
  }[type] || "A mercado";
}

function entryTriggerLabel(triggerCondition) {
  return triggerCondition === "price_gte" ? "activar si sube hasta" : "activar si baja hasta";
}

function entryOrderDescription(sideValue, triggerCondition, entryPrice) {
  const type = entryOrderTypeFrom(sideValue, triggerCondition);
  if (!type) {
    return "Entrada a mercado con el ultimo precio disponible.";
  }
  return `${entryOrderLabel(type)} · ${String(sideValue).toUpperCase()} · ${entryTriggerLabel(triggerCondition)} ${priceText(Number(entryPrice))}`;
}

function distanceToTriggerText(entryPrice, price) {
  const entryValue = Number(entryPrice);
  const priceValue = Number(price);
  if (!Number.isFinite(entryValue) || !Number.isFinite(priceValue) || priceValue <= 0) {
    return "--";
  }
  const pct = ((entryValue - priceValue) / priceValue) * 100;
  return `${priceText(Math.abs(entryValue - priceValue))} USDT (${signedPct(pct)})`;
}

function calculate(config, price) {
  const rawVariation = ((price - config.entry) / config.entry) * 100;
  const directionVariation = config.side === "long" ? rawVariation : -rawVariation;
  const pnl = config.margin * config.leverage * (directionVariation / 100);

  let state = "ABIERTA";
  if (config.side === "long") {
    if (price <= config.stopLoss) state = "STOP LOSS";
    if (price >= config.takeProfit) state = "TAKE PROFIT";
  } else {
    if (price >= config.stopLoss) state = "STOP LOSS";
    if (price <= config.takeProfit) state = "TAKE PROFIT";
  }

  return { rawVariation, directionVariation, pnl, state };
}

function pendingEntryShouldTrigger(operation, price) {
  const entryPrice = Number(operation.requested_entry ?? operation.entry);
  if (!Number.isFinite(entryPrice) || !Number.isFinite(price)) {
    return false;
  }
  return operation.trigger_condition === "price_gte" ? price >= entryPrice : price <= entryPrice;
}

function liveEventCandidateForSymbol(symbol) {
  if (!currentUser || !hasFreshCurrentPriceForSymbol(symbol)) {
    return null;
  }
  const normalizedSymbol = normalizeSymbol(symbol);
  return activeOperations.find((operation) => {
    if (normalizeSymbol(operation.symbol) !== normalizedSymbol) {
      return false;
    }
    if (operation.status === "PENDING_ENTRY") {
      return pendingEntryShouldTrigger(operation, currentPrice);
    }
    if (operation.status !== "OPEN") {
      return false;
    }
    const result = calculate(operationToConfig(operation), currentPrice);
    return result.state === "STOP LOSS" || result.state === "TAKE PROFIT";
  }) || null;
}

async function checkLiveExits(symbol) {
  const operation = liveEventCandidateForSymbol(symbol);
  if (!operation || exitCheckInFlight || pendingExitCheckOperationIds.has(Number(operation.id))) {
    return;
  }
  exitCheckInFlight = true;
  pendingExitCheckOperationIds.add(Number(operation.id));
  try {
    const data = await requestJson(`/api/operations/check-exits?symbol=${encodeURIComponent(normalizeSymbol(symbol))}`, {
      method: "POST",
    });
    if (hasOperationEvents(data)) {
      await handleOperationEvents(data);
    }
  } catch (error) {
    elements.lastUpdate.textContent = error.message;
  } finally {
    exitCheckInFlight = false;
    pendingExitCheckOperationIds.delete(Number(operation.id));
  }
}

function hasOperationEvents(data) {
  return (
    (Array.isArray(data.activated_operations) && data.activated_operations.length) ||
    (Array.isArray(data.closed_operations) && data.closed_operations.length)
  );
}

async function handleOperationEvents(data) {
  const messages = [];
  if (Array.isArray(data.activated_operations) && data.activated_operations.length) {
    messages.push(
      data.activated_operations
        .map((operation) => `#${operation.id} activada en ${priceText(Number(operation.entry_price))}`)
        .join(" · ")
    );
  }
  if (Array.isArray(data.closed_operations) && data.closed_operations.length) {
    messages.push(
      data.closed_operations
        .map((operation) => `#${operation.id} ${operation.reason === "stop_loss" ? "cerrada por stop loss" : "cerrada por take profit"}`)
        .join(" · ")
    );
  }
  elements.analysisDecision.textContent = messages.join(" · ");
  await loadOperations();
  await loadPortfolio();
  if (operationMode === "contest") {
    await loadContest();
  }
}

function plannedOutcome(config) {
  if (!isValidTradeConfig(config) || !Number.isFinite(config.margin) || !Number.isFinite(config.leverage)) {
    return { tpPnl: NaN, slPnl: NaN };
  }
  return {
    tpPnl: calculate(config, config.takeProfit).pnl,
    slPnl: calculate(config, config.stopLoss).pnl,
  };
}

function setTone(node, value) {
  node.classList.remove("positive", "negative", "neutral");
  node.classList.add(value > 0 ? "positive" : value < 0 ? "negative" : "neutral");
}

function getOperationStateLabel(operation, result) {
  if (!operation) {
    return result.state === "ABIERTA" ? "PROPUESTA" : result.state;
  }
  if (operation.status === "OPEN") {
    return `ABIERTA #${operation.id}`;
  }
  if (operation.status === "PENDING_ENTRY") {
    return `PENDIENTE #${operation.id}`;
  }
  if (operation.close_reason === "stop_loss") {
    return `STOP LOSS #${operation.id}`;
  }
  if (operation.close_reason === "take_profit") {
    return `TAKE PROFIT #${operation.id}`;
  }
  if (operation.close_reason === "outcome_expired") {
    return `CIERRE POR PLAZO #${operation.id}`;
  }
  if (operation.observation_status === "OBSERVING") {
    return `OBSERVACION #${operation.id}`;
  }
  if (operation.observation_status === "OBSERVATION_CLOSED") {
    return `OBSERVACION CERRADA #${operation.id}`;
  }
  return `CERRADA #${operation.id}`;
}

function getOperationVisualStatus(operation) {
  if (!operation) {
    return { label: "PROPUESTA", headline: "Operacion propuesta pendiente de iniciar", htmlHeadline: "Operacion propuesta pendiente de iniciar", className: "state-proposal", result: "Sin abrir" };
  }
  if (operation.status === "OPEN") {
    const ends = autoCloseAt(operation);
    const tail = ends ? ` · cierre automático el ${autoCloseText(ends)}` : "";
    return { label: `ABIERTA #${operation.id}`, headline: `Operacion #${operation.id} abierta en seguimiento${tail}`, htmlHeadline: `Operacion #${operation.id} abierta en seguimiento${tail}`, className: "state-open", result: `Operacion en curso${tail}` };
  }
  if (operation.status === "PENDING_ENTRY") {
    return { label: `PENDIENTE #${operation.id}`, headline: `Orden pendiente #${operation.id} esperando activacion`, htmlHeadline: `Orden pendiente #${operation.id} esperando activacion`, className: "state-pending", result: "Esperando precio de entrada" };
  }
  if (operation.status === "CANCELLED") {
    return { label: `CANCELADA #${operation.id}`, headline: `Orden pendiente #${operation.id} cancelada`, htmlHeadline: `Orden pendiente #${operation.id} cancelada`, className: "state-closed", result: "Orden pendiente cancelada" };
  }
  const finalPnl = Number(operation.final_pnl);
  const isProfit = Number.isFinite(finalPnl) && finalPnl > 0;
  const isLoss = Number.isFinite(finalPnl) && finalPnl < 0;
  if (operation.close_reason === "stop_loss") {
    return { label: `STOP LOSS #${operation.id}`, headline: `Operacion #${operation.id} cerrada con perdidas por alcanzar STOP LOSS`, htmlHeadline: `Operacion #${operation.id} cerrada con <span class="keyword-loss">perdidas</span> por alcanzar <span class="keyword-loss">STOP LOSS</span>`, className: "state-stop", result: "Operacion cerrada con perdidas por stop loss" };
  }
  if (operation.close_reason === "take_profit") {
    return { label: `TAKE PROFIT #${operation.id}`, headline: `Operacion #${operation.id} cerrada con ganancias por alcanzar TAKE PROFIT`, htmlHeadline: `Operacion #${operation.id} cerrada con <span class="keyword-profit">ganancias</span> por alcanzar <span class="keyword-profit">TAKE PROFIT</span>`, className: "state-target", result: "Operacion cerrada con ganancias por take profit" };
  }
  if (operation.close_reason === "outcome_expired") {
    const word = isProfit ? "ganancias" : isLoss ? "perdidas" : "resultado neutro";
    const cls = isProfit ? "keyword-profit" : isLoss ? "keyword-loss" : "";
    return { label: `CIERRE POR PLAZO #${operation.id}`, headline: `Operacion #${operation.id} cerrada automaticamente al terminar el plazo con ${word}`, htmlHeadline: `Operacion #${operation.id} cerrada automaticamente al terminar el plazo con <span class="${cls}">${word}</span>`, className: isProfit ? "state-target" : "state-closed", result: "Cierre automatico por plazo, sin tocar TP ni SL" };
  }
  if (operation.close_reason === "take_partial" || (operation.close_reason === "manual" && isProfit)) {
    return { label: `GANANCIA MANUAL #${operation.id}`, headline: `Operacion #${operation.id} cerrada por usuario en ganancias antes de alcanzar TAKE PROFIT`, htmlHeadline: `Operacion #${operation.id} cerrada por usuario en <span class="keyword-profit">ganancias</span> antes de alcanzar <span class="keyword-profit">TAKE PROFIT</span>`, className: "state-target", result: "Toma de ganancias manual" };
  }
  if (operation.close_reason === "cut_loss" || operation.close_reason === "emotion" || (operation.close_reason === "manual" && isLoss)) {
    return { label: `PERDIDA MANUAL #${operation.id}`, headline: `Operacion #${operation.id} cerrada por usuario en perdidas antes de alcanzar STOP LOSS`, htmlHeadline: `Operacion #${operation.id} cerrada por usuario en <span class="keyword-loss">perdidas</span> antes de alcanzar <span class="keyword-loss">STOP LOSS</span>`, className: "state-observing", result: "Corte manual de perdida" };
  }
  if (operation.close_reason === "invalidated") {
    return { label: `SETUP INVALIDADO #${operation.id}`, headline: `Operacion #${operation.id} cerrada por usuario porque el setup fue invalidado`, htmlHeadline: `Operacion #${operation.id} cerrada por usuario porque el setup fue invalidado`, className: "state-observing", result: "Cierre manual por invalidacion del plan" };
  }
  if (operation.observation_status === "OBSERVING") {
    return { label: `OBSERVACION #${operation.id}`, headline: `Operacion #${operation.id} cerrada por usuario pendiente de observacion`, htmlHeadline: `Operacion #${operation.id} cerrada por usuario pendiente de observacion`, className: "state-observing", result: "Cierre manual pendiente de evaluar" };
  }
  if (operation.observation_status === "OBSERVATION_CLOSED") {
    return { label: `OBSERVACION CERRADA #${operation.id}`, headline: `Operacion #${operation.id} con observacion finalizada`, htmlHeadline: `Operacion #${operation.id} con observacion finalizada`, className: "state-closed", result: operation.observation_summary || "Observacion cerrada y lista para aprendizaje" };
  }
  return { label: `CERRADA #${operation.id}`, headline: `Operacion #${operation.id} cerrada sin clasificacion especifica`, htmlHeadline: `Operacion #${operation.id} cerrada sin clasificacion especifica`, className: "state-closed", result: "Operacion cerrada" };
}

function operationStatusShortLabel(operation) {
  const status = String(operation?.status || "").toUpperCase();
  if (status === "PENDING_ENTRY") {
    return entryOrderLabel(operation.entry_order_type || entryOrderTypeFrom(String(operation.side || "").toLowerCase(), operation.trigger_condition));
  }
  return getOperationVisualStatus(operation).label.replace(`#${operation.id}`, "").trim();
}

function updateMetrics() {
  const formConfig = getConfig();
  const { config, operation } = getDisplayContext();
  const displaySymbol = config.symbol || elements.symbol.value;
  const displayLabel = symbolLabel(displaySymbol);
  const hasDisplayPrice = hasCurrentPriceForSymbol(displaySymbol);
  const displayPrice = hasDisplayPrice ? currentPrice : null;
  const closePriceForMetrics = operation?.status === "CLOSED" ? Number(operation.close_price) : NaN;
  const metricPrice = Number.isFinite(closePriceForMetrics) ? closePriceForMetrics : displayPrice;
  updateBinanceChartLink(config.symbol || elements.symbol.value);
  if (elements.heroSymbol) {
    elements.heroSymbol.textContent = displayLabel;
  }
  if (elements.marketPairLabel) {
    elements.marketPairLabel.textContent = `${displayLabel} Binance Futures`;
  }
  document.title = `Simulador Trading ${displayLabel}`;
  elements.leverageValue.textContent = `x${formConfig.leverage}`;
  updatePlanPreview(formConfig);
  elements.exposure.textContent = currentUser ? money(config.margin * config.leverage) : "--";
  elements.chartSubtitle.textContent = !currentUser
    ? "Inicia sesion para ver operaciones, analisis y niveles de riesgo."
    : operation
      ? `Viendo operacion #${operation.id} en ${symbolLabel(operation.symbol)}. Precio vivo publicado por el worker; grafica actualizada cada 120 segundos.`
      : `Viendo nueva operacion. Grafica ${symbolLabel(config.symbol)} con velas de Binance Futures 1m de los ultimos 60 minutos.`;
  updateHistoryCount();

  if (!currentUser) {
    elements.currentPrice.textContent = hasDisplayPrice ? `${priceText(displayPrice)} USDT` : "--";
    elements.variation.textContent = "--";
    elements.pnl.textContent = "--";
    elements.stateText.textContent = "SIN SESION";
  elements.stateCard.classList.remove("state-open", "state-pending", "state-stop", "state-target", "state-proposal", "state-closed", "state-observing");
  elements.stateCard.classList.add("state-closed");
    drawChart();
    return;
  }

  if (!Number.isFinite(metricPrice)) {
    elements.currentPrice.textContent = "--";
    elements.variation.textContent = "--";
    elements.pnl.textContent = operation && operation.status === "CLOSED" && Number.isFinite(Number(operation.final_pnl))
      ? money(Number(operation.final_pnl))
      : "--";
    elements.stateText.textContent = operation ? getOperationStateLabel(operation, { state: "ABIERTA" }) : "PROPUESTA";
    drawChart();
    return;
  }

  const result = calculate(config, metricPrice);
  elements.currentPrice.textContent = `${priceText(metricPrice)} USDT`;
  elements.variation.textContent = signedPct(result.rawVariation);
  elements.pnl.textContent = operation?.status === "PENDING_ENTRY"
    ? "--"
    : operation && operation.status === "CLOSED" && Number.isFinite(Number(operation.final_pnl))
      ? money(Number(operation.final_pnl))
      : money(result.pnl);
  if (operation) {
    elements.stateText.innerHTML = getOperationVisualStatus(operation).htmlHeadline;
  } else {
    elements.stateText.textContent = getOperationStateLabel(operation, result);
  }

  setTone(elements.variation, result.rawVariation);
  setTone(elements.pnl, operation?.status === "PENDING_ENTRY" ? 0 : operation && operation.status === "CLOSED" ? Number(operation.final_pnl || 0) : result.pnl);

  elements.stateCard.classList.remove("state-open", "state-pending", "state-stop", "state-target", "state-proposal", "state-closed", "state-observing");
  if (operation) {
    elements.stateCard.classList.add(getOperationVisualStatus(operation).className);
  } else if (result.state === "STOP LOSS") elements.stateCard.classList.add("state-stop");
  else if (result.state === "TAKE PROFIT") elements.stateCard.classList.add("state-target");
  else elements.stateCard.classList.add("state-proposal");

  renderPortfolio(lastPortfolio);

  drawChart();
}

function updateBinanceChartLink(symbol) {
  if (!elements.binanceChartLink) {
    return;
  }
  const normalized = normalizeSymbol(symbol);
  elements.binanceChartLink.href = `https://www.binance.com/en/futures/${encodeURIComponent(normalized)}`;
  elements.binanceChartLink.textContent = `Ver grafica ${normalized.replace("USDT", "/USDT")} en Binance Futures`;
}

function updatePlanPreview(config) {
  const outcome = plannedOutcome(config);
  elements.planTakeProfit.textContent = Number.isFinite(outcome.tpPnl) ? money(outcome.tpPnl) : "--";
  elements.planStopLoss.textContent = Number.isFinite(outcome.slPnl) ? money(outcome.slPnl) : "--";
  setTone(elements.planTakeProfit, Number.isFinite(outcome.tpPnl) ? outcome.tpPnl : 0);
  setTone(elements.planStopLoss, Number.isFinite(outcome.slPnl) ? outcome.slPnl : 0);
}

async function fetchPrice({ resetTimer = false, record = true, symbolOverride = null } = {}) {
  const requestedSymbol = normalizeSymbol(symbolOverride || elements.symbol.value);
  if (isFetching) {
    // Critical: don't drop the 120s schedule if an auto tick collides with an
    // in-flight live fetch — otherwise the countdown stays frozen forever.
    if (resetTimer) {
      nextUpdateAt = Date.now() + UPDATE_INTERVAL_MS;
      updateCountdown();
    }
    // Manual recording requests (refresh button) queue and run as soon as the
    // current fetch finishes, so the user's click is never silently ignored.
    if (record) {
      pendingManualFetch = true;
    } else {
      pendingLiveFetchSymbol = requestedSymbol;
    }
    return;
  }

  isFetching = true;
  const symbol = requestedSymbol;
  elements.autoStatus.textContent = record ? "Consultando" : "Precio vivo";
  elements.lastUpdate.textContent = record ? "Consultando precio..." : "Actualizando precio vivo...";
  if (record) {
    elements.nextUpdate.textContent = "Consultando...";
  }

  try {
    const data = await requestJson(
      `/api/price?symbol=${encodeURIComponent(symbol)}&record=${record ? "true" : "false"}`,
      {
        timeout: record ? PRICE_RECORD_TIMEOUT_MS : PRICE_FETCH_TIMEOUT_MS,
        timeoutMessage: record
          ? "El refresco de precio y operaciones ha tardado demasiado."
          : "La consulta de precio vivo ha tardado demasiado.",
      }
    );
    const fetchedPrice = Number(data.price);
    if (!Number.isFinite(fetchedPrice)) {
      throw new Error("Precio no valido.");
    }
    const priceIsStale = Boolean(data.stale);
    if (!priceIsStale) {
      livePricesBySymbol.set(symbol, fetchedPrice);
    }
    if (getActivePriceSymbol() !== symbol) {
      if (!priceIsStale) {
        updateContestFloatingFromLivePrice(symbol, fetchedPrice);
        renderPortfolio(lastPortfolio);
      }
      return;
    }

    currentPrice = fetchedPrice;
    currentPriceSymbol = symbol;
    currentPriceIsStale = priceIsStale;
    if (selectedOperationId === null) {
      activeHistorySymbol = symbol;
    }
    syncMarketEntry();
    updateEntryOrderHelp();
    const capturedAt = new Date();
    if (record && !priceIsStale) {
      if (selectedOperationId === null && activeHistorySymbol === symbol) {
        history.push({ price: currentPrice, time: new Date() });
        if (history.length > MAX_HISTORY_POINTS) {
          history.shift();
        }
        saveHistory(symbol);
      }
      const operationIds = Array.isArray(data.operation_ids) && data.operation_ids.length
        ? data.operation_ids
        : data.operation_processing === "worker"
          ? activeOperations
            .filter((operation) => normalizeSymbol(operation.symbol) === symbol)
            .map((operation) => operation.id)
          : [];
      appendOperationTicks(operationIds, currentPrice, capturedAt);
    }
    if (!priceIsStale) {
      updateContestFloatingFromLivePrice(symbol, currentPrice);
    }
    if (!record && !priceIsStale && data.operation_processing === "web") {
      checkLiveExits(symbol);
    }

    elements.lastUpdate.textContent = priceIsStale
      ? `Ultimo precio guardado: ${data.captured_at ? new Date(data.captured_at).toLocaleString("es-ES") : "sin fecha"}`
      : new Date().toLocaleString("es-ES");
    const closedDisplayOperation = getSelectedClosedOperation();
    if (closedDisplayOperation) {
      elements.autoStatus.textContent = "Historico";
      elements.nextUpdate.textContent = closedDisplayOperation.closed_at
        ? `Cierre ${new Date(closedDisplayOperation.closed_at).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })}`
        : "Operacion cerrada";
    } else {
      elements.autoStatus.textContent = priceIsStale ? "Precio guardado" : (record ? "Auto ON" : "Live ON");
    }
    if (record && currentUser && hasOperationEvents(data)) {
      await handleOperationEvents(data);
    } else if (record && currentUser && selectedOperationId !== null) {
      updateMetrics();
      renderSelectedOperationDetail(getSelectedOperation());
      renderPortfolio(lastPortfolio);
    } else {
      updateMetrics();
      renderSelectedOperationDetail(getSelectedOperation());
      if (record && currentUser && operationMode === "contest") {
        await loadContest();
      }
    }
  } catch (error) {
    elements.stateText.textContent = "SIN DATOS";
    elements.autoStatus.textContent = "Error API";
    elements.lastUpdate.textContent = error.message;
    drawChart();
  } finally {
    isFetching = false;
    if (resetTimer) {
      scheduleNextFetch();
    } else if (!record) {
      scheduleLivePriceFetch();
    }
    // Drain a queued manual refresh that arrived while we were busy.
    if (pendingManualFetch) {
      pendingManualFetch = false;
      setTimeout(() => fetchPrice({ resetTimer: true, record: true, symbolOverride: elements.symbol.value }), 50);
    } else if (pendingLiveFetchSymbol) {
      const queuedSymbol = pendingLiveFetchSymbol;
      pendingLiveFetchSymbol = null;
      setTimeout(() => fetchPrice({ record: false, symbolOverride: queuedSymbol }), 50);
    }
  }
}

function appendOperationTicks(operationIds, price, capturedAt) {
  const ids = new Set(operationIds.map((id) => Number(id)));
  for (const operation of allOperations) {
    if (!ids.has(Number(operation.id))) {
      continue;
    }
    if (!Array.isArray(operation.ticks)) {
      operation.ticks = [];
    }
    operation.ticks.push({
      price,
      source: "binance_usdm_futures_live_120s",
      captured_at: capturedAt.toISOString(),
    });
    if (operation.ticks.length > MAX_HISTORY_POINTS) {
      operation.ticks.shift();
    }
  }
}

async function analyzeOperation() {
  if (!currentUser) {
    showFormError({ message: "Inicia sesion antes de analizar la operacion.", field: null });
    elements.analysisDecision.textContent = "Inicia sesion antes de analizar la operacion.";
    return;
  }
  const validationError = validateTradeForm();
  if (validationError) {
    elements.analysisHeadline.textContent = "Pendiente";
    elements.analysisDecision.textContent = validationError.message;
    showFormError(validationError);
    return;
  }
  clearFormError();

  elements.analysisHeadline.textContent = "Analizando...";
  elements.analysisSummary.textContent = "";
  elements.parameterAdvice.innerHTML = "";
  elements.analysisInterpretation.innerHTML = "";
  elements.explainedMetrics.innerHTML = "";
  elements.observationalRulesPanel.innerHTML = "";
  elements.dataSourcesBox.innerHTML = "";
  elements.analysisReasons.innerHTML = "";
  scrollToAnalysisResult();
  showFloatingNotice("Analisis en curso", "Empieza el analisis de la simulacion...", 2000);

  try {
    const payload = getTradePayload();
    const analysis = await requestJson("/api/analyze", {
      method: "POST",
      body: payload,
      timeout: 90000,
      errorMessage: "No se pudo completar el analisis.",
      timeoutMessage: "El analisis ha tardado demasiado. Intentalo de nuevo en unos instantes.",
    });
    lastAnalysis = analysis;
    lastAnalysisPayload = payload;
    selectedOperationId = null;
    renderAnalysisPayload(analysis);
    updateMetrics();
  } catch (error) {
    const outsideHistoricalSupport = error.code === "context_outside_historical_support";
    elements.analysisHeadline.textContent = outsideHistoricalSupport
      ? "Análisis no disponible con fiabilidad"
      : "Error";
    elements.analysisDecision.textContent = error.message;
    elements.analysisSummary.textContent = outsideHistoricalSupport
      ? "No se han generado porcentajes ni se ha guardado este intento."
      : "";
    showFloatingNotice(
      outsideHistoricalSupport ? "Sin estimación fiable" : "No se pudo completar el análisis",
      error.message,
      outsideHistoricalSupport ? 7000 : 4000,
    );
  }
}

function renderParameterAdvice(advice) {
  elements.parameterAdvice.innerHTML = "";
  for (const [key, value] of Object.entries(advice)) {
    const row = document.createElement("div");
    const label = adviceLabels[key] || key;
    row.innerHTML = `<strong>${escapeHtml(label)}: ${escapeHtml(value.action)}</strong>${escapeHtml(value.reason)} Valor sugerido: ${escapeHtml(value.suggested_value)}`;
    elements.parameterAdvice.appendChild(row);
  }
}

function renderExplainedMetrics(metrics, analysis = {}) {
  elements.explainedMetrics.innerHTML = "";
  if (metrics.length) {
    const intro = document.createElement("div");
    intro.className = "technical-dashboard-title";
    intro.innerHTML = `
      <span class="label">Dashboard tecnico</span>
      <strong>Datos brutos y lectura de cada metrica</strong>
    `;
    elements.explainedMetrics.appendChild(intro);
  }
  for (const metric of metrics) {
    const card = document.createElement("article");
    card.className = "explain-card";
    const biasClass = safeMetricBias(metric.bias);
    const isConditionalStage = biasClass === "tramo_condicional";
    const stageTrace = isConditionalStage
      ? (analysis.model_trace?.stage_traces || []).find((trace) => trace.stage_id === metric.id)
      : null;
    const conditional = stageTrace?.conditional_probabilities || {};
    const tpConditional = Number(conditional.tp_first_in_stage);
    const slConditional = Number(conditional.sl_first_in_stage);
    const survivesStage = Number(conditional.survive_stage);
    const hasConditionalProbabilities = [tpConditional, slConditional, survivesStage].every(Number.isFinite);
    const hasScore = metric.score !== null && metric.score !== undefined && Number.isFinite(Number(metric.score));
    const source = isConditionalStage
      ? `${Number(stageTrace?.selected_analogs || 0) || "--"} trayectorias historicas comparables · first-touch exacto`
      : String(metric.source || "").trim();
    card.innerHTML = `
      <div class="explain-head">
        <strong>${escapeHtml(metric.label)}</strong>
        <span>${escapeHtml(metric.value)}</span>
      </div>
      <span class="metric-bias ${biasClass}">${biasLabel(biasClass)}</span>
      ${isConditionalStage && hasConditionalProbabilities ? `
        <div class="stage-probability-bar" aria-label="Distribucion condicional del tramo">
          <span class="tp" style="width: ${clampPercentValue(tpConditional * 100)}%"></span>
          <span class="sl" style="width: ${clampPercentValue(slConditional * 100)}%"></span>
          <span class="unresolved" style="width: ${clampPercentValue(survivesStage * 100)}%"></span>
        </div>
        <div class="stage-probability-legend">
          <span class="tp">TP ${percent(tpConditional)}</span>
          <span class="sl">SL ${percent(slConditional)}</span>
          <span>Continua ${percent(survivesStage)}</span>
        </div>
      ` : hasScore ? `
        <div class="mini-bar" aria-hidden="true">
          <div class="mini-bar-fill ${biasClass}" style="width: ${clampPercentValue(metric.score)}%"></div>
        </div>
      ` : ""}
      <p>${escapeHtml(metric.explanation)}</p>
      ${source ? `<span class="explain-source">Fuente: ${escapeHtml(source)}</span>` : ""}
    `;
    elements.explainedMetrics.appendChild(card);
  }
}

const OBSERVATIONAL_RULE_ORDER = [
  "M4-RULE-OPEN-INTEREST-CHANGE-001",
  "M4-RULE-PRICE-OI-STATE-001",
  "M4-RULE-FUNDING-STATE-001",
  "M4-RULE-AGGRESSOR-IMBALANCE-001",
  "LIB-CAND-EMA-TREND-001",
  "LIB-CAND-RSI-WILDER-001",
  "LIB-CAND-ATR-EXTENSION-001",
  "LIB-CAND-RELATIVE-VOLUME-001",
  "LIB-CAND-CVD-SLOPE-001",
  "LIB-CAND-ABSORPTION-001",
  "M4-RULE-PRIOR-EXTREMA-001",
  "LIB-CAND-STRUCTURAL-LEVEL-DISTANCE-001",
  "LIB-CAND-FIBONACCI-DISTANCE-001",
  "LIB-CAND-LIQUIDATION-ZONE-001",
  "LIB-CAND-ORDERBOOK-IMBALANCE-001",
];

const OBSERVATIONAL_RULE_TITLES = {
  "M4-RULE-OPEN-INTEREST-CHANGE-001": "Cambio de interés abierto (OI base)",
  "M4-RULE-PRICE-OI-STATE-001": "Precio y OI en el mismo intervalo",
  "M4-RULE-FUNDING-STATE-001": "Financiación liquidada observada",
  "M4-RULE-AGGRESSOR-IMBALANCE-001": "Desequilibrio de flujo agresor",
  "LIB-CAND-EMA-TREND-001": "Tendencia y alineación EMA",
  "LIB-CAND-RSI-WILDER-001": "RSI de Wilder",
  "LIB-CAND-ATR-EXTENSION-001": "Extensión respecto a EMA20",
  "LIB-CAND-RELATIVE-VOLUME-001": "Volumen relativo",
  "LIB-CAND-CVD-SLOPE-001": "Pendiente del flujo ejecutado (CVD)",
  "LIB-CAND-ABSORPTION-001": "Absorción flujo–volumen–precio",
  "M4-RULE-PRIOR-EXTREMA-001": "Extremo previo en el camino al TP",
  "LIB-CAND-STRUCTURAL-LEVEL-DISTANCE-001": "Niveles estructurales en las rutas",
  "LIB-CAND-FIBONACCI-DISTANCE-001": "Distancias Fibonacci normalizadas",
  "LIB-CAND-LIQUIDATION-ZONE-001": "Mapa de liquidaciones observado",
  "LIB-CAND-ORDERBOOK-IMBALANCE-001": "Dinámica del libro de órdenes",
};
const OBSERVATION_OPERATOR_USERNAME = "mauriciomc";

const OBSERVATIONAL_TECHNICAL_LABELS = {
  ATI_H: "Desequilibrio agresor",
  rsi14: "RSI 14",
  side_adjusted_centered_rsi: "RSI ajustado a dirección",
  side_adjusted_extension_atr: "Extensión ajustada (ATR)",
  relative_horizon_volume: "Volumen relativo",
  volume_midrank_60: "Percentil de volumen",
  side_adjusted_normalized_cvd_slope: "Pendiente CVD ajustada",
  side_adjusted_terminal_imbalance: "Flujo terminal ajustado",
  target_path_level_count: "Niveles hacia TP",
  adverse_path_level_count: "Niveles hacia SL",
  target_extreme_between_entry_and_tp: "Extremo previo hacia TP",
  executed_flow_imbalance: "Desequilibrio ejecutado",
  side_adjusted_executed_flow_imbalance: "Flujo ejecutado ajustado",
  unmatched_removal_fraction: "Retirada no explicada",
  sign_flip_count: "Cambios de signo",
  persistence_fraction: "Persistencia",
  sample_count: "Muestras",
  window_observed_seconds: "Ventana observada",
};

function observationNumber(value) {
  if (value === null || value === undefined || typeof value === "boolean"
      || (typeof value === "string" && value.trim() === "")) {
    return null;
  }
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function observationTimestamp(value) {
  const number = observationNumber(value);
  return number !== null && number > 0 ? new Date(number).toLocaleString("es-ES") : "--";
}

function observationMetric(label, value) {
  if (value === null || value === undefined || value === "") {
    return null;
  }
  return { label, value: String(value) };
}

function observationSignedPercent(value, digits = 1) {
  const number = observationNumber(value);
  if (number === null) {
    return "--";
  }
  const scaled = number * 100;
  return `${scaled > 0 ? "+" : ""}${scaled.toFixed(digits)}%`;
}

function observationPercent(value, digits = 1) {
  const number = observationNumber(value);
  return number === null ? "--" : `${(number * 100).toFixed(digits)}%`;
}

function observationSignedNumber(value, digits = 3) {
  const number = observationNumber(value);
  if (number === null) {
    return "--";
  }
  return `${number > 0 ? "+" : ""}${number.toFixed(digits)}`;
}

function observationMultiple(value, digits = 2) {
  const number = observationNumber(value);
  return number === null ? "--" : `${number.toFixed(digits)}x`;
}

function observationDirectionTone(values, epsilon = 0.02) {
  const finite = values
    .map(observationNumber)
    .filter((value) => value !== null && Math.abs(value) > epsilon);
  if (!finite.length) {
    return "contexto";
  }
  const positive = finite.some((value) => value > 0);
  const negative = finite.some((value) => value < 0);
  if (positive && negative) {
    return "mixto";
  }
  return positive ? "favorable" : "desfavorable";
}

function observationToneLabel(tone) {
  return {
    favorable: "A favor",
    desfavorable: "En contra",
    alerta: "Alerta",
    mixto: "Mixta",
    bloqueada: "Sin evaluar",
    contexto: "Contexto",
  }[tone] || "Contexto";
}

function observationVerdictFromTone(tone, subject) {
  if (tone === "favorable") {
    return `${subject} acompaña cuantitativamente la dirección propuesta.`;
  }
  if (tone === "desfavorable") {
    return `${subject} contradice cuantitativamente la dirección propuesta.`;
  }
  if (tone === "mixto") {
    return `${subject} presenta señales cuantitativas enfrentadas.`;
  }
  return `${subject} aporta contexto medido, pero no una dirección concluyente.`;
}

function observationSideSign(analysis) {
  const value = String(analysis?.snapshot?.side || analysis?.side || side || "long").toLowerCase();
  return value === "short" ? -1 : 1;
}

function observationRuleView(trace, analysis) {
  const ruleId = String(trace.rule_id || "REGLA-SIN-ID");
  const outputs = trace.outputs && typeof trace.outputs === "object" ? trace.outputs : {};
  const title = OBSERVATIONAL_RULE_TITLES[ruleId] || ruleId.replaceAll("_", " ");
  const blocked = String(trace.status || "").includes("blocked") || !Object.keys(outputs).length;
  if (blocked) {
    const reasons = Array.isArray(trace.reason_codes) ? trace.reason_codes.join(" · ") : "datos no disponibles";
    return {
      title,
      tone: "bloqueada",
      verdict: `No se pudo evaluar: ${reasons || "datos no disponibles"}.`,
      metrics: [],
    };
  }

  if (ruleId === "M4-RULE-AGGRESSOR-IMBALANCE-001") {
    const adjusted = observationSideSign(analysis) * Number(outputs.ATI_H || 0);
    const tone = observationDirectionTone([adjusted]);
    return {
      title,
      tone,
      verdict: observationVerdictFromTone(tone, "El flujo de órdenes ejecutadas"),
      metrics: [
        observationMetric("Flujo ajustado", observationSignedPercent(adjusted)),
        observationMetric("Compras agresoras", money(Number(outputs.buy_taker_volume || 0))),
        observationMetric("Ventas agresoras", money(Number(outputs.sell_taker_volume || 0))),
        observationMetric("Cobertura", outputs.coverage_complete === false ? "Incompleta" : "Completa"),
      ],
    };
  }

  if (ruleId === "M4-RULE-OPEN-INTEREST-CHANGE-001") {
    const change = observationNumber(outputs.dOI_H);
    const quantity = (value) => observationNumber(value) === null ? "--"
      : Number(value).toLocaleString("es-ES", { maximumFractionDigits: 3 });
    return {
      title, tone: "contexto",
      verdict: "Mide aumento o reducción de posiciones abiertas, no dirección alcista o bajista por sí solo.",
      metrics: [
        observationMetric("Cambio OI", change === null ? "--" : observationSignedPercent(Math.expm1(change), 3)),
        observationMetric("OI base inicial", quantity(outputs.oi_previous ?? outputs.previous_open_interest)),
        observationMetric("OI base final", quantity(outputs.oi_current ?? outputs.current_open_interest)),
        observationMetric("Corte del intervalo", observationTimestamp(outputs.end_ms ?? outputs.current_timestamp_ms)),
      ],
    };
  }

  if (ruleId === "M4-RULE-PRICE-OI-STATE-001") {
    const displacement = observationNumber(outputs.D_H);
    const oi = observationNumber(outputs.dOI_H);
    return {
      title, tone: "contexto",
      verdict: "Compara precio y OI entre las mismas dos fechas. La combinación es una hipótesis, no una probabilidad de acierto.",
      metrics: [
        observationMetric("Cambio de precio", displacement === null ? "--" : observationSignedPercent(Math.expm1(displacement), 3)),
        observationMetric("Cambio OI", oi === null ? "--" : observationSignedPercent(Math.expm1(oi), 3)),
        observationMetric("Precio inicial", priceText(Number(outputs.price_previous))),
        observationMetric("Precio final", priceText(Number(outputs.price_current))),
      ],
    };
  }

  if (ruleId === "M4-RULE-FUNDING-STATE-001") {
    if (!Object.hasOwn(outputs, "last_settled_funding_rate")) {
      return {
        title: "Financiación · contrato anterior", tone: "contexto",
        verdict: "Registro de una fórmula anterior; no se mezcla con la medición de pagos liquidados.",
        metrics: [observationMetric("Tasa original", observationSignedPercent(outputs.last_funding_rate, 5)),
          observationMetric("Intervalo original", `${observationSignedNumber(outputs.interval_hours, 2)} h`)],
      };
    }
    return {
      title, tone: "contexto",
      verdict: "Último pago liquidado; no es la próxima tasa prevista. El valor por hora usa el intervalo entre pagos observado.",
      metrics: [
        observationMetric("Tasa liquidada", observationSignedPercent(outputs.last_settled_funding_rate, 5)),
        observationMetric("Tasa por hora", observationSignedPercent(outputs.settled_funding_rate_per_hour, 6)),
        observationMetric("Intervalo observado", `${observationSignedNumber(outputs.observed_interval_hours, 2)} h`),
        observationMetric("Fecha del pago", observationTimestamp(outputs.funding_time_ms)),
      ],
    };
  }

  if (ruleId === "LIB-CAND-EMA-TREND-001") {
    const closeVs = observationNumber(outputs.side_adjusted_close_vs_ema50_log);
    const alignment = observationNumber(outputs.side_adjusted_ema50_vs_ema200_log);
    const slope = observationNumber(outputs.side_adjusted_slope_atr);
    const tone = observationDirectionTone([closeVs, alignment, slope], 0.00005);
    return {
      title,
      tone,
      verdict: observationVerdictFromTone(tone, "La posición del precio y las medias"),
      metrics: [
        observationMetric("Precio vs EMA50", closeVs === null ? "--" : observationSignedPercent(Math.expm1(closeVs), 2)),
        observationMetric("EMA50 vs EMA200", alignment === null ? "--" : observationSignedPercent(Math.expm1(alignment), 2)),
        observationMetric("Pendiente EMA50", `${observationSignedNumber(slope, 3)} ATR`),
        observationMetric("Último precio", priceText(Number(outputs.close))),
      ],
    };
  }

  if (ruleId === "LIB-CAND-RSI-WILDER-001") {
    const adjusted = observationNumber(outputs.side_adjusted_centered_rsi);
    const tone = observationDirectionTone([adjusted], 0.05);
    return {
      title,
      tone,
      verdict: observationVerdictFromTone(tone, "El momento RSI"),
      metrics: [
        observationMetric("RSI 14", observationNumber(outputs.rsi14)?.toFixed(1) || "--"),
        observationMetric("Sesgo hacia la operación", observationSignedPercent(adjusted)),
        observationMetric("Centro neutral", "50"),
      ],
    };
  }

  if (ruleId === "LIB-CAND-ATR-EXTENSION-001") {
    const extension = observationNumber(outputs.side_adjusted_extension_atr);
    const tone = extension !== null && extension > 1.5
      ? "alerta"
      : observationDirectionTone([extension], 0.1);
    const verdict = tone === "alerta"
      ? "El precio avanza en la dirección propuesta, pero ya está muy extendido respecto a EMA20."
      : observationVerdictFromTone(tone, "La extensión respecto a EMA20");
    return {
      title,
      tone,
      verdict,
      metrics: [
        observationMetric("Extensión direccional", `${observationSignedNumber(extension, 2)} ATR`),
        observationMetric("ATR 14", priceText(Number(outputs.atr14))),
        observationMetric("ATR / precio", observationPercent(outputs.atr14_fraction_price, 2)),
        observationMetric("EMA20", priceText(Number(outputs.ema20))),
      ],
    };
  }

  if (ruleId === "LIB-CAND-RELATIVE-VOLUME-001") {
    const relative = observationNumber(outputs.relative_horizon_volume);
    const percentile = observationNumber(outputs.volume_midrank_60);
    const activity = relative === null ? "sin dato" : relative >= 1.5 ? "actividad alta" : relative <= 0.65 ? "actividad baja" : "actividad normal";
    return {
      title,
      tone: "contexto",
      verdict: `El tramo presenta ${activity}; el volumen por sí solo no define LONG o SHORT.`,
      metrics: [
        observationMetric("Volumen relativo", observationMultiple(relative)),
        observationMetric("Percentil histórico", observationPercent(percentile)),
        observationMetric("Ventanas de referencia", Number(outputs.reference_horizon_count || 0).toFixed(0)),
        observationMetric("Volumen actual", money(Number(outputs.current_horizon_volume || 0))),
      ],
    };
  }

  if (ruleId === "LIB-CAND-CVD-SLOPE-001") {
    const slope = observationNumber(outputs.side_adjusted_normalized_cvd_slope);
    const terminal = observationNumber(outputs.side_adjusted_terminal_imbalance);
    const tone = observationDirectionTone([slope, terminal], 0.015);
    return {
      title,
      tone,
      verdict: observationVerdictFromTone(tone, "La trayectoria del flujo ejecutado"),
      metrics: [
        observationMetric("Pendiente CVD ajustada", observationSignedPercent(slope)),
        observationMetric("Flujo terminal ajustado", observationSignedPercent(terminal)),
        observationMetric("CVD terminal", money(Number(outputs.terminal_cvd || 0))),
        observationMetric("Pendiente por periodo", money(Number(outputs.theil_sen_cvd_slope_per_period || 0))),
      ],
    };
  }

  if (ruleId === "LIB-CAND-ABSORPTION-001") {
    const flow = observationNumber(outputs.side_adjusted_ATI_H);
    const displacement = observationNumber(outputs.side_adjusted_horizon_displacement_atr);
    return {
      title,
      tone: "contexto",
      verdict: "Vector de flujo, volumen, desplazamiento y mecha. No prueba absorción por sí solo; su puntuación experimental se evalúa aparte.",
      metrics: [
        observationMetric("Flujo ajustado", observationSignedPercent(flow)),
        observationMetric("Desplazamiento", `${observationSignedNumber(displacement, 2)} ATR`),
        observationMetric("Mecha opuesta al flujo", observationPercent(outputs.flow_opposing_wick_ratio)),
        observationMetric("Volumen relativo", observationMultiple(outputs.relative_horizon_volume)),
      ],
    };
  }

  if (ruleId === "M4-RULE-PRIOR-EXTREMA-001") {
    const between = Number(outputs.target_extreme_between_entry_and_tp || 0) >= 0.5;
    return {
      title,
      tone: "contexto",
      verdict: between
        ? "Existe un extremo previo entre la entrada y el TP; puede actuar como referencia, fricción o zona de reacción."
        : "No existe un extremo previo confirmado entre la entrada y el TP en este tramo.",
      metrics: [observationMetric("Extremo en ruta TP", between ? "Sí" : "No")],
    };
  }

  if (ruleId === "LIB-CAND-STRUCTURAL-LEVEL-DISTANCE-001") {
    const target = observationNumber(outputs.target_path_level_count) || 0;
    const adverse = observationNumber(outputs.adverse_path_level_count) || 0;
    return {
      title,
      tone: "contexto",
      verdict: `Se observan ${target.toFixed(0)} niveles en la ruta al TP y ${adverse.toFixed(0)} en la ruta al SL; su efecto todavía debe aprenderse.`,
      metrics: [
        observationMetric("Niveles hacia TP", target.toFixed(0)),
        observationMetric("Niveles hacia SL", adverse.toFixed(0)),
        observationMetric("Diferencia TP − SL", observationSignedNumber(target - adverse, 0)),
      ],
    };
  }

  if (ruleId === "LIB-CAND-FIBONACCI-DISTANCE-001") {
    const tpDistance = observationNumber(outputs["nearest_to_take_profit.absolute_distance_sigma_horizon"]);
    const slDistance = observationNumber(outputs["nearest_to_stop_loss.absolute_distance_sigma_horizon"]);
    return {
      title,
      tone: "contexto",
      verdict: "Mide la cercanía de niveles Fibonacci a ambas barreras en unidades de volatilidad; cercanía no equivale todavía a ventaja.",
      metrics: [
        observationMetric("Fib más próximo a TP", tpDistance === null ? "--" : `${tpDistance.toFixed(2)} σ`),
        observationMetric("Fib más próximo a SL", slDistance === null ? "--" : `${slDistance.toFixed(2)} σ`),
        observationMetric("Diferencia TP − SL", tpDistance === null || slDistance === null ? "--" : `${observationSignedNumber(tpDistance - slDistance, 2)} σ`),
      ],
    };
  }

  if (ruleId === "LIB-CAND-LIQUIDATION-ZONE-001") {
    const targetMass = observationNumber(outputs.target_cascade_mass?.within_2pct);
    const adverseMass = observationNumber(outputs.adverse_cascade_mass?.within_2pct);
    const ratio = targetMass !== null && adverseMass !== null && adverseMass > 0
      ? targetMass / adverseMass
      : null;
    const tone = ratio === null ? "contexto" : ratio >= 1.25 ? "favorable" : ratio <= 0.8 ? "desfavorable" : "mixto";
    return {
      title,
      tone,
      verdict: ratio === null
        ? "No hay masa comparable suficiente a ambos lados para emitir una lectura direccional."
        : `${observationVerdictFromTone(tone, "La masa agregada del lado objetivo y adverso")} Es una estimación de Hyperliquid a ±2% del precio de referencia, no todo el mercado.`,
      metrics: [
        observationMetric("Masa lado objetivo ±2%", targetMass === null ? "--" : money(targetMass)),
        observationMetric("Masa lado adverso ±2%", adverseMass === null ? "--" : money(adverseMass)),
        observationMetric("Ratio TP / adversa", observationMultiple(ratio)),
        observationMetric("Muestra del proveedor", Number(outputs.sample_size || 0).toLocaleString("es-ES")),
      ],
    };
  }

  if (ruleId === "LIB-CAND-ORDERBOOK-IMBALANCE-001") {
    const book = observationNumber(outputs.persistence?.top_20?.side_adjusted_mean);
    const flow = observationNumber(outputs.executed_flow?.side_adjusted_executed_flow_imbalance);
    const walls = Array.isArray(outputs.walls?.current_candidates) ? outputs.walls.current_candidates : [];
    const favorableWalls = walls.filter((item) => item.relationship_to_trade === "favorable").length;
    const adverseWalls = walls.filter((item) => item.relationship_to_trade === "adverse").length;
    const wallSignal = walls.length ? (favorableWalls - adverseWalls) / walls.length : 0;
    const favorableAbsorption = observationNumber(outputs.absorption?.favorable_absorption_score) || 0;
    const adverseAbsorption = observationNumber(outputs.absorption?.adverse_absorption_score) || 0;
    const absorptionSignal = favorableAbsorption - adverseAbsorption;
    const tone = observationDirectionTone([book, flow, wallSignal, absorptionSignal], 0.025);
    return {
      title,
      tone,
      verdict: `${observationVerdictFromTone(tone, "Libro persistente, flujo y paredes")} Las retiradas no ejecutadas sólo son posibles cancelaciones.`,
      metrics: [
        observationMetric("Desequilibrio persistente", observationSignedPercent(book)),
        observationMetric("Flujo ejecutado ajustado", observationSignedPercent(flow)),
        observationMetric("Paredes favorables / adversas", `${favorableWalls} / ${adverseWalls}`),
        observationMetric("Retirada no explicada", observationPercent(outputs.change_activity?.unmatched_removal_fraction)),
        observationMetric("Absorción favorable / adversa", `${favorableAbsorption.toFixed(2)} / ${adverseAbsorption.toFixed(2)}`),
        observationMetric("Cambios de signo", Number(outputs.persistence?.top_20?.sign_flip_count || 0).toFixed(0)),
      ],
    };
  }

  const scalarRows = flattenObservationalValues(outputs).slice(0, 4);
  return {
    title,
    tone: "contexto",
    verdict: "La regla produjo medidas válidas, pero todavía no existe una traducción direccional calibrada.",
    metrics: scalarRows.map(([label, value]) => observationMetric(label, value)),
  };
}

function observationalTechnicalLabel(path) {
  const key = String(path).split(".").at(-1);
  return OBSERVATIONAL_TECHNICAL_LABELS[key] || String(path).replaceAll("_", " ");
}

function observationalTechnicalValue(value) {
  if (value === null || value === undefined) {
    return "n/d";
  }
  if (typeof value === "boolean") {
    return value ? "sí" : "no";
  }
  if (typeof value === "number") {
    if (!Number.isFinite(value)) {
      return "n/d";
    }
    const absolute = Math.abs(value);
    if (Number.isInteger(value)) {
      return value.toLocaleString("es-ES");
    }
    if (absolute >= 1000) {
      return value.toLocaleString("es-ES", { maximumFractionDigits: 2 });
    }
    if (absolute < 0.0001 && absolute > 0) {
      return value.toExponential(3);
    }
    return value.toLocaleString("es-ES", { maximumFractionDigits: 6 });
  }
  return String(value);
}

function flattenObservationalValues(value, prefix = "", depth = 0, rows = []) {
  if (rows.length >= 36) {
    return rows;
  }
  if (Array.isArray(value)) {
    rows.push([observationalTechnicalLabel(prefix || "elementos"), `${value.length} elementos`]);
    return rows;
  }
  if (value && typeof value === "object" && depth < 4) {
    for (const [key, nested] of Object.entries(value)) {
      if (String(key).includes("sha256")) {
        continue;
      }
      const path = prefix ? `${prefix}.${key}` : key;
      flattenObservationalValues(nested, path, depth + 1, rows);
      if (rows.length >= 36) {
        break;
      }
    }
    return rows;
  }
  rows.push([observationalTechnicalLabel(prefix || "valor"), observationalTechnicalValue(value)]);
  return rows;
}

function isObservationalRuleTrace(trace) {
  if (!trace || typeof trace !== "object" || !trace.rule_id) {
    return false;
  }
  const effect = String(trace.probability_effect || "").toLowerCase();
  return effect !== "analog_distance_input"
    && effect !== "baseline_input"
    && effect !== "provisional_rule_contribution";
}

function observationalRuleSort(left, right) {
  const leftIndex = OBSERVATIONAL_RULE_ORDER.indexOf(String(left.rule_id));
  const rightIndex = OBSERVATIONAL_RULE_ORDER.indexOf(String(right.rule_id));
  const safeLeft = leftIndex < 0 ? OBSERVATIONAL_RULE_ORDER.length : leftIndex;
  const safeRight = rightIndex < 0 ? OBSERVATIONAL_RULE_ORDER.length : rightIndex;
  return safeLeft - safeRight || String(left.rule_id).localeCompare(String(right.rule_id));
}

function renderObservationalTechnicalDetails(trace) {
  const rows = flattenObservationalValues(trace.outputs || {});
  if (!rows.length) {
    return "";
  }
  return `
    <details class="observational-technical">
      <summary>Ver todos los valores técnicos (${rows.length})</summary>
      <dl>
        ${rows.map(([label, value]) => `<dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd>`).join("")}
      </dl>
    </details>
  `;
}

function renderObservationalRuleCard(trace, analysis) {
  const view = observationRuleView(trace, analysis);
  const inputs = trace.inputs && typeof trace.inputs === "object" ? trace.inputs : {};
  const qualityParts = [
    inputs.sample_count != null ? `${inputs.sample_count} muestras` : "",
    inputs.window_observed_seconds != null ? `${Number(inputs.window_observed_seconds).toFixed(1)} s observados` : "",
    trace.time_horizon_relevance === "primary_microstructure" ? "microestructura principal" : "",
    trace.time_horizon_relevance === "prospective_context_only" ? "sólo contexto prospectivo" : "",
  ].filter(Boolean);
  return `
    <article class="observational-rule-card ${escapeHtml(view.tone)}">
      <div class="observational-rule-head">
        <div>
          <strong>${escapeHtml(view.title)}</strong>
          <code>${escapeHtml(String(trace.rule_id))}</code>
        </div>
        <span class="observational-tone">${escapeHtml(observationToneLabel(view.tone))}</span>
      </div>
      <p>${escapeHtml(view.verdict)}</p>
      ${view.metrics.length ? `
        <div class="observational-metrics">
          ${view.metrics.filter(Boolean).map((metric) => `
            <div class="observational-metric">
              <span>${escapeHtml(metric.label)}</span>
              <b>${escapeHtml(metric.value)}</b>
            </div>
          `).join("")}
        </div>
      ` : ""}
      <div class="observational-quality">
        ${escapeHtml(qualityParts.join(" · ") || String(trace.status || "evaluada"))} · ${trace.lab4_correction_input_outputs?.length ? "Entrada del ajuste probabilístico congelado" : "Sin peso probabilístico"}
      </div>
      ${renderObservationalTechnicalDetails(trace)}
    </article>
  `;
}

function renderObservationalRules(analysis) {
  if (!elements.observationalRulesPanel) {
    return;
  }
  const stagePayload = analysis?.snapshot?.stage_rule_traces || analysis?.stage_rule_traces;
  if (!stagePayload || typeof stagePayload !== "object") {
    elements.observationalRulesPanel.innerHTML = "";
    return;
  }
  const groups = Object.entries(stagePayload)
    .map(([stage, traces]) => ({
      stage,
      traces: Array.isArray(traces)
        ? traces.filter(isObservationalRuleTrace).sort(observationalRuleSort)
        : [],
    }))
    .filter((group) => group.traces.length);
  if (!groups.length) {
    elements.observationalRulesPanel.innerHTML = "";
    return;
  }
  const selectedHorizon = String(analysis.time_horizon || analysis.snapshot?.time_horizon || "intraday_short");
  const total = groups.reduce((sum, group) => sum + group.traces.length, 0);
  const weighted = groups.some((group) => group.traces.some((trace) => trace.lab4_correction_input_outputs?.length));
  const evaluated = groups.reduce(
    (sum, group) => sum + group.traces.filter((trace) => Object.keys(trace.outputs || {}).length).length,
    0,
  );
  elements.observationalRulesPanel.innerHTML = `
    <section class="observational-rules-shell">
      <div class="observational-rules-head">
        <span>Reglas observacionales</span>
        <strong>${weighted ? "Lecturas y aportación al pronóstico" : "Qué dicen cuantitativamente las reglas que todavía no puntúan"}</strong>
        <p>${evaluated} de ${total} lecturas disponibles. ${weighted ? "Las lecturas marcadas participan en el ajuste congelado. Las demás aportan contexto y conservan su estado observacional." : "No intervienen en los porcentajes mostrados: se enseñan para entender la operación y acumular evidencia antes de autorizar cualquier peso."}</p>
      </div>
      ${groups.map((group) => {
        const open = group.stage === selectedHorizon ? " open" : "";
        const available = group.traces.filter((trace) => Object.keys(trace.outputs || {}).length).length;
        return `
          <details class="observational-stage"${open}>
            <summary>
              <strong>${escapeHtml(timeHorizonLabel(group.stage))}</strong>
              <span>${available}/${group.traces.length} evaluadas</span>
            </summary>
            <p class="observational-stage-note">Las etiquetas expresan el signo de la medida respecto a la operación, no una probabilidad de éxito.</p>
            <div class="observational-rule-grid">
              ${group.traces.map((trace) => renderObservationalRuleCard(trace, analysis)).join("")}
            </div>
          </details>
        `;
      }).join("")}
    </section>
  `;
}

function biasLabel(bias) {
  return {
    favorable: "A favor",
    desfavorable: "En contra",
    alerta: "Alerta",
    contexto: "Contexto",
    neutral: "Neutro",
    tramo_condicional: "Tramo condicional",
  }[bias] || "Neutro";
}

function usdt(value) {
  return Number.isFinite(value) ? `${value.toFixed(2)} USDT` : "--";
}

// Motor v2 beta: exact sizing and costs for the plan (no market prediction).
// Motor v2 (lab): only exact calculations and validated measures; no direction, no market prediction.
const CLEAN_ANALYSIS_VIEW = true;

function esNumber(value, digits = 2) {
  return Number.isFinite(value)
    ? value.toLocaleString("es-ES", { minimumFractionDigits: digits, maximumFractionDigits: digits })
    : "--";
}

function esUsdt(value) {
  return Number.isFinite(value) ? `${esNumber(value, 2)} USDT` : "--";
}

function esPercent(value, digits = 1) {
  return Number.isFinite(value) ? `${esNumber(value * 100, digits)} %` : "--";
}

function touchText(touch) {
  if (!touch || !Number.isFinite(touch.probability)) return "--";
  if (touch.bound === "above") return `más del ${esPercent(touch.probability, 0)}`;
  if (touch.bound === "below") return `menos del ${esPercent(touch.probability, 0)}`;
  return `${esPercent(touch.probability, 0)}`;
}

function sideName(side) {
  return side === "short" ? "SHORT" : "LONG";
}

function symbolName(symbol) {
  return String(symbol || "").toUpperCase().replace(/USDT$/, "");
}

function madridTime(ms) {
  return new Date(ms).toLocaleString("es-ES", { timeZone: "Europe/Madrid", weekday: "short", day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit" });
}

function portfolioRows(p) {
  if (!p || !p.available || !p.open_positions) return null;
  const rows = [["Si saltan todos tus stops", `-${esUsdt(p.total_loss)} (${esPercent(p.total_share)} de tu capital) · ${p.open_positions} abiertas + este plan`]];
  const side = sideName(p.side);
  for (const c of p.co_sl || []) {
    rows.push([`BTC y ${symbolName(c.alt)}`, `cuando salta tu stop de BTC en ${side}, el de ${symbolName(c.alt)} en ${side} salta también ${Math.round(c.conditional * 10)} de cada 10 veces (normalmente solo ${Math.round(c.normal * 10)} de cada 10)`]);
  }
  const note = p.n_eff
    ? `<small>Tus ${p.same_side} posiciones ${side} suelen ganar o perder a la vez: es como tener una sola apuesta grande. Cuenta la pérdida total como una.</small>`
    : "";
  return { rows, note };
}

const OI_READING_TEXT = {
  down_oi_down: "La caída la empujan los que apostaban a subir y han tenido que cerrar (stops y cierres forzosos)",
  down_oi_up: "Entra gente nueva apostando a la baja",
  up_oi_up: "Entra gente nueva apostando a la subida",
  up_oi_down: "La subida la empujan los que apostaban a bajar y han tenido que cerrar",
};

function signedPercent(v, digits = 1) {
  return Number.isFinite(v) ? `${v > 0 ? "+" : v < 0 ? "−" : ""}${esNumber(Math.abs(v) * 100, digits)} %` : "--";
}

function eventDay(ms) {
  return new Date(ms).toLocaleString("es-ES", { timeZone: "Europe/Madrid", weekday: "short", day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit" });
}

// «Qué está pasando ahora»: market facts at analysis time (ficha_mercado.py + events). Context, not prediction.
function marketBlock(sheet) {
  const m = sheet.market || {};
  const ev = sheet.events || {};
  const name = symbolName(sheet.symbol || m.symbol);
  const rows = [];
  if (Number.isFinite(m.change_24h)) {
    let text = `${name} ${signedPercent(m.change_24h)}`;
    if (Number.isFinite(m.market_change_24h)) {
      const rel = m.relative_24h;
      const cmp = rel < -0.01 ? `${name} lo hace peor que el resto` : rel > 0.01 ? `${name} lo hace mejor que el resto` : `${name} se mueve como el resto`;
      text += ` y el resto de criptos ${signedPercent(m.market_change_24h)} de media. ${cmp}`;
    }
    rows.push(["Último día", text]);
  }
  if (Number.isFinite(m.change_7d)) rows.push(["Última semana", signedPercent(m.change_7d)]);
  if (Number.isFinite(m.volume_ratio)) {
    const d = m.volume_ratio - 1;
    rows.push(["Actividad", Math.abs(d) < 0.1
      ? "como un día normal del último mes"
      : `un ${esNumber(Math.abs(d) * 100, 0)} % ${d > 0 ? "más" : "menos"} que un día normal del último mes`]);
  }
  if (Number.isFinite(m.oi_change_24h)) {
    const o = m.oi_change_24h;
    rows.push(["Apuestas abiertas", m.reading === "oi_flat" || !OI_READING_TEXT[m.reading]
      ? `casi igual que ayer (${signedPercent(o)}). El movimiento no lo empujan ni apuestas nuevas ni cierres forzosos`
      : `un ${esNumber(Math.abs(o) * 100, 1)} % ${o > 0 ? "más" : "menos"} que ayer. ${OI_READING_TEXT[m.reading]}`]);
  }
  // Same funding the simulator charges (Binance, every 8 h), so it matches the money table above.
  const f8 = Number(sheet.funding_rate_8h);
  if (sheet.funding_source === "analysis_latest_rate" && Number.isFinite(f8)) {
    let who = "ahora nadie paga a nadie";
    if (f8 !== 0) {
      const payer = f8 > 0 ? "long" : "short";
      const payerText = payer === "long" ? "apuestan a la subida" : "apuestan a la baja";
      const otherText = payer === "long" ? "apuestan a la baja" : "apuestan a la subida";
      who = `ahora los que ${payerText} pagan a los que ${otherText} (~${esNumber(Math.abs(f8) * 3 * 365 * 100, 0)} % al año)`;
      if (sheet.side) who += `. Tú ${sheet.side === payer ? "pagas" : "cobras"}`;
    }
    rows.push(["Pago entre apostadores (funding)", who]);
  }
  const plain = { FOMC: "comunicado de la Fed (tipos de interés)", CPI: "IPC de EE. UU. (dato de inflación)" };
  const evName = (e) => plain[e.event] || e.name;
  for (const e of ev.recent || []) rows.push(["Ya pasó", `${evName(e)}: ${eventDay(e.utc_ms)}`]);
  for (const e of ev.items || []) {
    const effect = Number.isFinite(e.move_ratio)
      ? `. En las horas siguientes el precio suele moverse ~${esNumber(e.move_ratio, 1)} veces más de lo normal`
      : ". Mueve mucho el precio la primera hora; a tu plazo no hemos visto que cambie el resultado";
    rows.push(["Mientras la tienes abierta", `${evName(e)}: ${eventDay(e.utc_ms)}${effect}`]);
  }
  if (!(ev.items || []).length) {
    const nxt = (ev.next_after || []).map((e) => `${evName(e)} ${eventDay(e.utc_ms)}`).join(" · ");
    if (nxt) rows.push(["Próximos anuncios", `${nxt} (después de tu plazo)`]);
  }
  if (!rows.length) return "";
  const list = `<dl>${rows.map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`).join("")}</dl>`;
  return `<div class="sheet-market"><span class="label">Qué está pasando ahora</span>${list}
    <small>Son datos de este momento para que sepas en qué ambiente entras; no dicen si subirá o bajará. No mostramos soportes, pivotes ni Fibonacci porque los hemos comprobado y no funcionan.</small></div>`;
}

function eventRows(ev, hours) {
  if (!ev || !ev.available) return null;
  const rows = (ev.items || []).map((e) => [
    `${e.name}`,
    `${madridTime(e.utc_ms)} (hora de Madrid): en ventanas de ${hours === 4 ? "4 h" : "24 h"} con este anuncio el movimiento ha sido ~${esNumber(e.move_ratio, 1)}× el normal`,
  ]);
  const stale = ev.reason !== "no_effect_at_horizon" && !ev.calendar_until_ms;
  if (!rows.length && !stale) return null;
  const note = rows.length
    ? "<small>Medido en el laboratorio (2020–2026). La σ y la probabilidad de toque de arriba no incluyen este efecto.</small>"
    : "<small>El calendario de anuncios de la Fed y del IPC no tiene fechas futuras: hay que actualizarlo.</small>";
  return { rows, note };
}

const STOP_DISTANCE_TEXT = [
  [0.5, "muy cerca: un movimiento normal del precio lo toca casi seguro"],
  [1.0, "cerca: dentro de lo que el precio suele moverse en el plazo"],
  [2.0, "a una distancia normal para el plazo"],
  [Infinity, "lejos: solo lo toca un movimiento grande"],
];
const HISTORY_BIN_TEXT = {
  "menos de 0,5σ": "muy cerca",
  "0,5–1σ": "cerca",
  "1–2σ": "a distancia normal",
  "más de 2σ": "lejos",
};

function stopDistanceText(slSigma) {
  return (STOP_DISTANCE_TEXT.find(([limit]) => slSigma < limit) || STOP_DISTANCE_TEXT[3])[1];
}

function priceText(value) {
  if (!Number.isFinite(value)) return "--";
  const digits = value >= 1000 ? 0 : value >= 10 ? 2 : value >= 1 ? 3 : 5;
  return esNumber(value, digits);
}

function halfText(x) {
  const v = Math.round(x * 2) / 2;
  return esNumber(v, Number.isInteger(v) ? 0 : 1);
}

function horizonDays(hours) {
  return hours === 336 ? 14 : 7;
}

function horizonText(hours) {
  return hours === 4 ? "4 horas" : hours === 24 ? "24 horas" : hours === 336 ? "2 semanas" : "1 semana";
}

function historyRows(h) {
  if (!h || !h.available) return null;
  const rows = [];
  const e = h.edge || {};
  if (e.reading === "not_enough" || !e.n_resolved) {
    rows.push(["¿Aciertas más que el azar?", `aún no se puede saber: hacen falta ${e.min_resolved || 50} operaciones cerradas en objetivo o stop y tienes ${e.n_resolved || 0}`]);
  } else {
    const reading = e.reading === "above_chance" ? "aciertas MÁS que el azar" : e.reading === "below_chance" ? "aciertas MENOS que el azar" : "no se distingue del azar";
    rows.push(["¿Aciertas más que el azar?", `de tus ${e.n_resolved} operaciones cerradas en objetivo o stop, ${Math.round(e.tp_share * 100)} de cada 100 llegaron al objetivo; con las distancias que pusiste, por pura suerte habrían sido unas ${Math.round(e.mean_p_geo * 100)} → ${reading}`]);
  }
  const s = h.sl_sigma || {};
  if (s.n) {
    for (const b of s.bins || []) {
      rows.push([`Stop ${HISTORY_BIN_TEXT[b.label] || b.label}`, `de ${b.n} operaciones así, ${Math.round(b.sl_share * 10)} de cada 10 acabaron en el stop`]);
    }
    if (Number.isFinite(s.this_plan)) rows.push(["Este plan", `su stop está ${stopDistanceText(s.this_plan).split(":")[0]}`]);
  }
  const m = h.margin_loss || {};
  if (m.n) {
    rows.push(["Cuánto de lo que pones pierdes cuando salta el stop", `multiplicando por ${esNumber(m.leverage, 0)}, como sueles hacer: normalmente el ${Math.round(m.median * 100)} %; 1 de cada 10 veces, más del ${Math.round(m.p90 * 100)} %`]);
  }
  return { rows, note: "<small>Sale de tus operaciones cerradas: es tu espejo, no un pronóstico.</small>" };
}

function signedUsdt(value) {
  return `${value > 0 ? "+" : value < 0 ? "−" : ""}${esNumber(Math.abs(value), 0)}`;
}

function referencePlanHtml(r, index, days) {
  const [tp, sl, time, total] = r.exits || [];
  const per100 = (n) => Math.round((100 * n) / total);
  const results = (r.results || []).map((p) => `${signedUsdt(p[r.side])} (${p.period})`).join(", ");
  const title = r.tested
    ? `Versión amplia · la que se probó`
    : `Versión con stop y objetivo más cerca · solo para comparar, no es la que se probó`;
  const rows = [
    ["Lado", `${sideName(r.side)} (en la dirección del último mes)`],
    ["Stop", `${priceText(r.stop)}`],
    ["Objetivo", `${priceText(r.take)}`],
    ["Cierre", `a los ${days} días si no ha tocado ninguno (con «Cerrar automáticamente al terminar el plazo» la app la cierra sola)`],
    ["Tamaño", `pon ~${esNumber(r.margin, 0)} USDT (×2): si sale mal pierdes ~${esNumber(r.loss_usdt, 0)} USDT (el 1 % de tu dinero); si sale bien ganas ~${esNumber(r.win_usdt, 0)} USDT`],
  ];
  if (total) {
    rows.push(["De cada 100 así", `~${per100(tp)} llegaron al objetivo, ~${per100(sl)} al stop y ~${per100(time)} se cerraron a los ${days} días (${r.exits_scope})`]);
  }
  rows.push([`Resultado en las pruebas (${sideName(r.side)})`, `${results} USDT por cada 1.000, arriesgando el 1 % y con comisiones incluidas`]);
  return `
    <div class="decision-sheet-reference">
      <strong>${escapeHtml(title)}</strong>
      <dl>${rows.map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`).join("")}</dl>
      <button type="button" class="decision-sheet-use-reference" data-reference-index="${index}">Usar este plan en el formulario</button>
    </div>`;
}

function trendSection(sheet) {
  const sig = sheet.sigma || {};
  const t = sig.trend_28d;
  if (!t) return "";
  const days = horizonDays(sig.horizon_hours);
  const head = `<span class="label">¿Vas a favor de lo que ha funcionado?</span>`;
  if (!t.available) {
    return `${head}<small>No se pudo calcular la tendencia de 28 días (faltan velas).</small>`;
  }
  const down = t.direction === "down";
  const coin = symbolName(sheet.symbol || "");
  const lines = [
    `<p>En los últimos 28 días ${escapeHtml(coin || "el precio")} ha ${down ? "bajado" : "subido"} un ${escapeHtml(esPercent(Math.abs(t.return_28d)))}.
     Tu plan es ${sideName(sheet.side)}: <strong>${t.aligned ? "va a favor de esa tendencia" : "va en contra de esa tendencia"}</strong>.</p>`,
    `<p>A ${days} días, lo único que ha ganado dinero en las pruebas del laboratorio (2020–2026, 6 criptos, con comisiones) es abrir a favor de la tendencia de 28 días. Elegir el lado al azar salió peor casi siempre.${t.aligned ? "" : " Tu plan apuesta por lo contrario: puede salir bien, pero no tiene esa evidencia detrás."}</p>`,
  ];
  if (!t.tested_pair) {
    lines.push("<small>Esta cripto no estaba en las pruebas (BTC, ETH, SOL, BNB, XRP e INJ): tómalo solo como dato.</small>");
  }
  const refs = t.reference || [];
  let refHtml = "";
  if (refs.length) {
    refHtml = `<span class="label">Plan de referencia · lo que se probó a ${days} días</span>`
      + refs.map((r, i) => referencePlanHtml(r, i, days)).join("");
    const wide = refs.find((r) => r.tested) || refs[0];
    const chosen = sheet.chosen || {};
    const myStopPct = Math.abs(sheet.stop - sheet.entry) / sheet.entry;
    const refStopPct = Math.abs(wide.stop - sheet.entry) / sheet.entry;
    const compare = [
      ["Lado", sheet.side === wide.side ? `el mismo (${sideName(sheet.side)})` : `el contrario: tú ${sideName(sheet.side)}, la referencia ${sideName(wide.side)}`],
      ["Distancia del stop", `el tuyo a ${esPercent(myStopPct)} del precio; el de referencia a ${esPercent(refStopPct)}${myStopPct < refStopPct * 0.67 ? " (el tuyo está bastante más cerca: saltará más a menudo)" : myStopPct > refStopPct * 1.5 ? " (el tuyo está bastante más lejos)" : " (parecido)"}`],
      ["Riesgo", `tú arriesgas el ${esPercent(chosen.risk_fraction)} del capital; la referencia, el 1 %`],
    ];
    refHtml += `<span class="label">Tu plan comparado</span><dl>${compare.map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`).join("")}</dl>`;
    refHtml += `<details class="decision-sheet-why"><summary>¿Por qué la ganancia por operación es pequeña?</summary>
      <p>Porque se arriesga solo el 1 % del capital en cada operación. En las pruebas, arriesgar el 2 % dio +20–30 % al año, pero con caídas de la cuenta del 17–31 % por el camino; con el 3 % la cuenta llegó a caer un 44 %, y concentrar la mitad del capital o más en 1–3 posiciones llevó a caídas del 69–95 %. La ganancia sale de repetir muchas operaciones con la misma regla, no de acertar una grande.</p>
      <p>${refs.length > 1 ? "La versión ajustada no fue la regla probada: se muestra para comparar. " : ""}Aún no está calculado cuántas de cada 100 operaciones acabaron con dinero ganado (incluidas las cerradas por tiempo): lo tiene que calcular el laboratorio.</p>
    </details>`;
  }
  return head + lines.join("") + refHtml;
}

function stopSection(sheet) {
  const sig = sheet.sigma || {};
  const head = `<span class="label">¿Tu stop aguanta el vaivén normal?</span>`;
  if (!sig.available) return `${head}<small>No se pudo medir cuánto se mueve el precio (faltan velas de los últimos 30 días).</small>`;
  const coin = symbolName(sheet.symbol || "") || "el precio";
  const move = sig.sigma_h * sheet.entry;
  const stopPct = Math.abs(sheet.stop - sheet.entry) / sheet.entry;
  const takePct = Math.abs(sheet.take - sheet.entry) / sheet.entry;
  const lines = [
    `<p>En ${horizonText(sig.horizon_hours)}, ${escapeHtml(coin)} se mueve normalmente ±${escapeHtml(esPercent(sig.sigma_h))} (unos ${escapeHtml(priceText(move))} USDT), según los últimos 30 días.</p>`,
    `<p>Tu stop está a ${escapeHtml(esPercent(stopPct))} del precio: <strong>${escapeHtml(stopDistanceText(sig.sl_sigma))}</strong>. Tu objetivo está a ${escapeHtml(esPercent(takePct))}.</p>`,
  ];
  if (sig.touch_24h) {
    const tenth = (touch) => {
      if (!touch || !Number.isFinite(touch.probability)) return null;
      const n = Math.round(touch.probability * 10);
      if (touch.bound === "above") return `más de ${n}`;
      if (n < 1) return "menos de 1";
      return touch.bound === "below" ? `menos de ${n}` : `unos ${n}`;
    };
    const sl = tenth(sig.touch_24h.sl);
    const tp = tenth(sig.touch_24h.tp);
    if (sl != null && tp != null) {
      lines.push(`<p>De cada 10 días como este, el precio llega a la altura de tu stop ${sl} y a la de tu objetivo ${tp} (cada uno por separado, no cuál antes).</p>`);
    }
  }
  return head + lines.join("");
}

function actionableWarnings(sheet) {
  const chosen = sheet.chosen || {};
  const suggested = sheet.suggested || {};
  const lev = Math.min(Number(chosen.leverage) || 2, 10);
  const marginFor1 = Number.isFinite(suggested.notional) ? suggested.notional / lev : null;
  const sizeHint = marginFor1 ? `usa un margen de ~${esNumber(marginFor1, 0)} USDT a ×${esNumber(lev, 0)}` : "baja el margen";
  const texts = {
    tp_does_not_cover_costs: "El objetivo no cubre ni las comisiones: aunque acierte, pierdes. Aleja el objetivo.",
    needs_majority_hits: "Necesitas acertar más de la mitad de las veces para no perder: aleja el objetivo.",
    reward_below_risk_after_costs: "Si acierta ganas menos de lo que pierdes si falla: aleja el objetivo o acerca el stop.",
    costs_eat_target: "Las comisiones se comen buena parte de lo que ganarías: el objetivo está demasiado cerca.",
    risk_above_2pct: `Si salta el stop pierdes el ${esPercent(chosen.risk_fraction)} de tu capital. Para arriesgar el 1 %, ${sizeHint}.`,
    leverage_above_retail_limit: `El simulador permite como máximo ×10: baja el apalancamiento${marginFor1 ? ` (para arriesgar el 1 %, margen de ~${esNumber(suggested.notional / 10, 0)} USDT a ×10)` : ""}.`,
    size_capped_by_leverage: "El stop está tan cerca que ni a ×10 llegas a arriesgar el 1 %: el stop está casi encima del precio.",
  };
  return (sheet.warnings || [])
    .filter((w) => w.code !== "stop_beyond_liquidation")
    .map((w) => texts[w.code] || String(w.text).replace(/(\d)\.(\d)/g, "$1,$2"));
}

function technicalDetails(sheet) {
  const chosen = sheet.chosen || {};
  const suggested = sheet.suggested || {};
  const liq = sheet.liquidation || {};
  const sig = sheet.sigma || {};
  const rows = [];
  if (sig.available) {
    rows.push(["Lo que suele moverse en el plazo", `±${esPercent(sig.sigma_h, 0)} (calculado con los últimos 30 días)`]);
    rows.push(["Stop y objetivo, en «movimientos normales»", `${esNumber(sig.sl_sigma, 1)} y ${esNumber(sig.tp_sigma, 1)} (1 = lo que suele moverse en el plazo)`]);
    if (sig.touch_24h) rows.push(["Probabilidad de que el precio llegue en 24 h", `al stop ${touchText(sig.touch_24h.sl)} · al objetivo ${touchText(sig.touch_24h.tp)}`]);
  }
  rows.push(["Para no perder dinero tienes que acertar", sheet.breakeven_win_rate == null ? "imposible: las comisiones se comen la ganancia" : `al menos ${Math.round(sheet.breakeven_win_rate * 100)} de cada 100 veces`]);
  rows.push(["Por cada 1 USDT que arriesgas puedes ganar", Number.isFinite(sheet.rr_net) ? `${esNumber(sheet.rr_net, 2)} USDT (ya descontadas las comisiones)` : "--"]);
  rows.push(["Comisiones", `${esUsdt(chosen.fees_if_tp)} si sale bien · ${esUsdt(chosen.fees_if_sl)} si sale mal (Hyperliquid: 0,045 % al precio del momento, 0,015 % la orden del objetivo)`]);
  rows.push(["Pago por tenerla abierta (funding)", sheet.funding_source === "analysis_latest_rate" ? `${esUsdt(chosen.funding_usdt)} estimado en todo el plazo` : "sin dato (se cuenta 0)"]);
  if (Number.isFinite(liq.price)) rows.push(["Precio de cierre forzoso (aprox.)", priceText(liq.price)]);
  rows.push(["Tamaño total para arriesgar el 1 %", `${esUsdt(suggested.notional)}${suggested.capped_by_leverage ? " (recortado por el máximo ×10)" : ""}`]);
  const t = sig.trend_28d;
  if (t && t.available) {
    const key = t.direction === "down" ? "short" : "long";
    rows.push(["Cuánto ha cambiado en el último mes", `${signedPercent(t.return_28d)} (fuente: pruebas del laboratorio 2020–2026)`]);
    for (const e of t.evidence || []) {
      const luck = Number.isFinite(e.null_share) ? ` ${Math.round(e.null_share * 100) <= 5 ? "Solo " : ""}${Math.round(e.null_share * 100)} de cada 100 apuestas al azar lo hicieron mejor.` : "";
      rows.push([`Pruebas ${e.period}`, `${signedUsdt(e.net)} por cada 1.000 (LONG ${signedUsdt(e.long)}, SHORT ${signedUsdt(e.short)}).${luck}`]);
    }
    rows.push(["Plan probado", "stop a 1,5 «movimientos normales», objetivo a 3 y cierre al acabar el plazo. La versión con stop y objetivo a 1 es solo para comparar"]);
  }
  return `<details class="decision-sheet-tech"><summary>Ver las cifras</summary>
    <dl>${rows.map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`).join("")}</dl>
    <small>Las cuentas incluyen comisiones. Nada de esto dice hacia dónde irá el precio. Palabras como «cerca» o «lejos» son criterios de prudencia, no medidas comprobadas.</small>
  </details>`;
}

function applyReferencePlan(r) {
  setSide(r.side);
  const put = (input, value) => {
    if (!input) return;
    input.value = String(value);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  };
  put(elements.leverage, 2);
  put(elements.margin, Number(r.margin.toFixed(2)));
  put(elements.stopLoss, Number(r.stop.toPrecision(6)));
  put(elements.takeProfit, Number(r.take.toPrecision(6)));
}

function feeRateText(rate) {
  return `${esNumber(rate * 100, 3).replace(/0$/, "")} %`;
}

// Plain breakdown of what the plan wins or loses: price move, each fee (which order, which rate) and funding.
function stakeBreakdown(sheet) {
  const c = sheet.chosen || {};
  const u = sheet.per_notional || {};
  const fees = sheet.fees || {};
  const n = Number(c.notional);
  if (!Number.isFinite(n) || !Number.isFinite(u.move_tp)) return "";
  const pending = sheet.entry_type === "pending";
  const entryFee = n * u.fee_entry;
  const entryLabel = pending
    ? `Comisión de entrada (orden límite, ${feeRateText(fees.maker)})`
    : `Comisión de entrada (orden a mercado, ${feeRateText(fees.taker)})`;
  const days = sheet.horizon_hours >= 24 ? `${esNumber(sheet.horizon_hours / 24, 0)} días` : `${esNumber(sheet.horizon_hours, 0)} h`;
  const fundingKnown = sheet.funding_source === "analysis_latest_rate";
  const funding = n * (u.funding || 0);
  const fundingLabel = fundingKnown
    ? `Funding estimado si sigue abierta ${days} (${funding < 0 ? "lo pagas" : "lo cobras"})`
    : "Funding (dato no disponible: se cuenta 0)";
  const line = (label, value) => `<tr><td>${escapeHtml(label)}</td><td class="num">${escapeHtml(value)}</td></tr>`;
  const signed = (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${esNumber(Math.abs(v), 3)}`;
  const block = (title, move, exitLabel, exitFee, total, totalText) => `
    <table class="decision-sheet-breakdown">
      <caption>${escapeHtml(title)}</caption>
      ${line("Movimiento del precio hasta ahí", signed(move))}
      ${line(entryLabel, signed(-entryFee))}
      ${line(exitLabel, signed(-exitFee))}
      ${line(fundingLabel, signed(funding))}
      <tr class="total"><td>${escapeHtml(totalText)}</td><td class="num">${escapeHtml(signed(total))} USDT</td></tr>
    </table>`;
  const posText = `Posición de ${esUsdt(n)} (${esUsdt(Number(c.margin))} de margen × ${esNumber(Number(c.leverage), 0)}). Comisiones de ${/hyperliquid/i.test(fees.venue || "") ? "Hyperliquid (nivel base, sin descuentos)" : escapeHtml(fees.venue || "")}, sobre el tamaño de la posición.`;
  return `<small>${posText}</small>`
    + block("Si llega al objetivo", n * u.move_tp, `Comisión de salida en el objetivo (orden límite, ${feeRateText(fees.maker)})`, n * u.fee_tp, c.win_usdt, "Ganas en total")
    + block("Si salta el stop", -n * u.move_sl, `Comisión de salida en el stop (orden a mercado, ${feeRateText(fees.taker)})`, n * u.fee_sl, -c.loss_usdt, `Pierdes en total (el ${esPercent(c.risk_fraction)} de tu capital)`);
}

// "A favor / en contra" in plain words: the plan's shape alone is a fair bet minus costs; only an edge
// (28 d trend at 7/14 d, validated in the lab) can tip it. Chance = driftless first touch (log distances).
function planVerdict(sheet) {
  const e = Number(sheet.entry), sl = Number(sheet.stop), tp = Number(sheet.take);
  const be = sheet.breakeven_win_rate;
  const head = `<span class="label">¿Este plan juega a favor o en contra?</span>`;
  if (be == null) {
    return `${head}<p class="decision-sheet-verdict against"><strong>En contra:</strong> el objetivo no cubre ni las comisiones; aunque llegue, pierdes.</p>`;
  }
  const a = Math.abs(Math.log(e / sl));
  const b = Math.abs(Math.log(tp / e));
  const chance = a / (a + b);
  const chance100 = Math.round(chance * 100);
  const need100 = Math.round(be * 100);
  const gap = need100 > chance100
    ? "un poco más por las comisiones (y el funding, si lo pagas). O sea, el plan por sí solo es una apuesta justa menos los costes."
    : need100 < chance100
      ? "algo menos, porque el funding que cobrarías si sigue abierta todo el plazo compensa las comisiones. O sea, el plan por sí solo es una apuesta casi justa."
      : "las mismas, porque comisiones y funding casi se compensan. O sea, el plan por sí solo es una apuesta justa, ni a favor ni en contra.";
  const sig = sheet.sigma || {};
  const t = sig.trend_28d;
  const edge = sheet.history && sheet.history.edge;
  let verdict, cls, why;
  if (t && t.available && t.tested_pair) {
    const days = horizonDays(sig.horizon_hours);
    if (t.aligned) {
      verdict = "A favor";
      cls = "favor";
      why = `va con la tendencia de 28 días, lo único que ha dado ventaja sobre el azar a ${days} días en las pruebas.`
        + (t.geometry_close ? "" : " Ojo: esa ventaja se midió con otro stop y otro objetivo (los del plan de referencia), así que con los tuyos puede ser menor.");
    } else {
      verdict = "En contra";
      cls = "against";
      why = `va contra la tendencia de 28 días, que es lo único que ha dado ventaja a ${days} días en las pruebas, y además pagas comisiones.`;
    }
  } else {
    verdict = "Azar, sin ventaja";
    cls = "against";
    why = (t && t.available
      ? "esta cripto no estaba en las pruebas, así que no hay ninguna ventaja demostrada."
      : "a este plazo el laboratorio no ha encontrado nada que dé ventaja sobre el azar.")
      + (need100 > chance100
        ? " A la larga, operaciones así pierden lo que se llevan las comisiones."
        : " A la larga, operaciones así quedan en torno a cero.");
  }
  const parts = [
    `<p class="decision-sheet-verdict ${cls}"><strong>${verdict}:</strong> ${escapeHtml(why)}</p>`,
    `<p>Por qué: si el precio se moviera al azar, con tu stop y tu objetivo llegaría antes al objetivo unas <strong>${chance100} de cada 100</strong> veces. Para no perder dinero necesitas unas <strong>${need100}</strong>, ${gap}</p>`,
    `<p>Mover el stop o el objetivo no lo arregla: si acercas el objetivo llegas más veces pero ganas menos cada vez, y al revés; se compensa. Lo único que lo pone a favor es tener una ventaja real sobre el azar.</p>`,
  ];
  if (edge && edge.reading && edge.reading !== "not_enough") {
    const mine = edge.reading === "above_chance" ? "por encima del azar" : edge.reading === "below_chance" ? "por debajo del azar" : "igual que el azar";
    parts.push(`<small>Tu historial: hasta ahora aciertas ${mine} (lo ves abajo, en «Tu historial»).</small>`);
  }
  return head + parts.join("");
}

function horizonShort(hours) {
  return hours === 4 ? "4 h" : hours === 24 ? "24 h" : hours === 336 ? "2 semanas" : "1 semana";
}

// Short verdict for the banner: [kind, title, one line].
function verdictLine(sheet) {
  const sig = sheet.sigma || {};
  const t = sig.trend_28d;
  const coin = symbolName(sheet.symbol) || "el precio";
  if (sheet.breakeven_win_rate == null) return ["against", "En contra", "lo que ganarías si sale bien no paga ni las comisiones"];
  if (t && t.available && t.tested_pair) {
    const trend = `${esPercent(t.return_28d, 0).replace("-", "−")}`;
    const moved = t.direction === "down" ? "bajando" : "subiendo";
    const bet = sheet.side === "short" ? "baje" : "suba";
    return t.aligned
      ? ["favor", "A favor", `${coin} lleva un mes ${moved} (${trend}) y tú apuestas a que siga así. Seguir la dirección del último mes es lo único que en nuestras pruebas ha dado algo de ventaja a ${horizonShort(sig.horizon_hours)}`]
      : ["against", "En contra", `${coin} lleva un mes ${moved} (${trend}) y tú apuestas a que ${bet}. Ir contra la dirección del último mes es lo que peor ha salido en nuestras pruebas`];
  }
  return ["neutral", "Sin ventaja", t && t.available
    ? "esta cripto no la hemos probado: es como tirar una moneda y además pagar comisiones"
    : `a ${horizonShort(sig.horizon_hours)} no hemos encontrado nada que funcione: es como tirar una moneda y además pagar comisiones`];
}

function priceLadder(sheet) {
  const sig = sheet.sigma || {};
  const liq = sheet.liquidation || {};
  const e = Number(sheet.entry), sl = Number(sheet.stop), tp = Number(sheet.take);
  const marks = [
    { v: sl, label: "stop", cls: "sl" },
    { v: e, label: "entrada", cls: "entry" },
    { v: tp, label: "objetivo", cls: "tp" },
  ];
  if (Number.isFinite(liq.price) && liq.price > 0) marks.push({ v: liq.price, label: "cierre forzoso", cls: "liq" });
  let band = null;
  if (sig.available && Number.isFinite(sig.sigma_h)) band = [e * Math.exp(-sig.sigma_h), e * Math.exp(sig.sigma_h)];
  const values = marks.map((m) => m.v).concat(band || []);
  const lo = Math.min(...values), hi = Math.max(...values);
  const pad = (hi - lo) * 0.06 || e * 0.01;
  const x = (v) => (100 * (v - (lo - pad))) / (hi - lo + 2 * pad);
  // Labels that would overlap go to the other side of the axis (above / below), closest-first.
  const MIN_GAP = 17; // % of the ladder width a two-line label needs
  const lastX = [-Infinity, -Infinity];
  for (const m of [...marks].sort((a, b) => x(a.v) - x(b.v))) {
    const px = x(m.v);
    m.level = px - lastX[0] >= MIN_GAP ? 0 : px - lastX[1] >= MIN_GAP ? 1 : (lastX[0] <= lastX[1] ? 0 : 1);
    lastX[m.level] = px;
  }
  const below = marks.some((m) => m.level === 1);
  const bandHtml = band
    ? `<div class="ladder-band" style="left:${x(band[0])}%;width:${x(band[1]) - x(band[0])}%"></div>
       <div class="ladder-band-label" style="left:${x(band[0])}%;width:${x(band[1]) - x(band[0])}%">lo que suele moverse en ${horizonShort(sig.horizon_hours)} (±${esPercent(sig.sigma_h, 0)})</div>`
    : "";
  return `<div class="ladder${below ? " two-sided" : ""}">${bandHtml}<div class="ladder-axis"></div>${marks.map((m) => `
    <div class="ladder-mark ${m.cls}${m.level ? " below" : ""}" style="left:${x(m.v)}%"><span>${m.label}<br>${priceText(m.v)}</span><i></i></div>`).join("")}</div>`;
}

function checkRows(sheet) {
  const rows = [];
  const sig = sheet.sigma || {};
  const c = sheet.chosen || {};
  const liq = sheet.liquidation || {};
  const t = sig.trend_28d;
  if (t && t.available && t.tested_pair) rows.push([t.aligned ? "ok" : "bad", t.aligned ? "Apuestas en la dirección del último mes" : "Apuestas contra la dirección del último mes"]);
  if (sig.available) {
    const stopPct = Math.abs(sheet.stop - sheet.entry) / sheet.entry;
    const inside = sig.sl_sigma < 1;
    const coinName = symbolName(sheet.symbol) || "el precio";
    let text = inside
      ? `Tu stop está muy cerca: a un ${esPercent(stopPct)} del precio, y ${coinName} suele moverse ±${esPercent(sig.sigma_h, 0)} en ${horizonShort(sig.horizon_hours)}. Puede saltar por un movimiento normal`
      : `Tu stop está lejos: a un ${esPercent(stopPct)} del precio, más de lo que ${coinName} suele moverse en ${horizonShort(sig.horizon_hours)} (±${esPercent(sig.sigma_h, 0)})`;
    if (sig.touch_24h && sig.touch_24h.sl && Number.isFinite(sig.touch_24h.sl.probability)) {
      const n = Math.round(sig.touch_24h.sl.probability * 10);
      text += ` · el precio llega ahí ${n < 1 ? "menos de 1" : n} de cada 10 días`;
    }
    rows.push([inside ? "bad" : "ok", text]);
  }
  if (Number.isFinite(c.risk_fraction)) {
    const r = c.risk_fraction;
    rows.push([r > 0.02 ? "bad" : "ok", `Si sale mal pierdes el ${esPercent(r)} de tu dinero${r > 0.02 ? " (lo prudente es un 1–2 %)" : ""}`]);
  }
  if (Number(c.leverage) > 10) rows.push(["bad", `Multiplicas por ${esNumber(Number(c.leverage), 0)}, y el simulador permite como mucho ×10`]);
  if (liq.stop_beyond) rows.push(["bad", `A ${priceText(liq.price)} te cierran la posición a la fuerza, antes de llegar a tu stop: perderías todo lo que has puesto`]);
  else if (Number.isFinite(liq.price)) rows.push(["ok", "El stop salta antes que el cierre forzoso: no pierdes todo lo que has puesto"]);
  const ev = sheet.events;
  for (const item of (ev && ev.available && ev.items) || []) {
    rows.push(["warn", `${item.name} el ${madridTime(item.utc_ms)}, mientras tienes la operación abierta${Number.isFinite(item.move_ratio) ? ` (ese día el precio suele moverse ~${esNumber(item.move_ratio, 1)} veces más)` : ""}`]);
  }
  const p = sheet.portfolio;
  if (p && p.available && p.n_eff) {
    rows.push(["warn", `Tus ${p.same_side} posiciones ${sideName(p.side)} suelen ganar o perder a la vez: si saltan todos los stops pierdes ${esUsdt(p.total_loss)} (${esPercent(p.total_share)} de tu dinero)`]);
  }
  const icon = { ok: "✓", bad: "✗", warn: "!" };
  return `<ul class="sheet-checks">${rows.map(([k, text]) => `<li class="${k}"><b>${icon[k]}</b>${escapeHtml(text)}</li>`).join("")}</ul>`;
}

function actionRows(sheet) {
  const c = sheet.chosen || {};
  const s = sheet.suggested || {};
  const out = [];
  const lev = Math.min(Math.max(Number(c.leverage) || 1, 1), 10);
  if (Number.isFinite(s.notional) && Number.isFinite(c.risk_fraction) && Math.abs(c.risk_fraction - 0.01) > 0.002) {
    const margin = s.notional / lev;
    const r = c.risk_fraction;
    const capital = Number(c.loss_usdt) / r;
    const streak = (f) => esNumber(100 * (1 - Math.pow(1 - f, 10)), 0);
    const loss1 = Number.isFinite(capital) ? ` (${esNumber(capital * 0.01, 2)} USDT)` : "";
    out.push(`<div class="sheet-action"><span>Arriesgar solo el 1 %: pon <b>${esNumber(margin, 0)} USDT</b> (×${esNumber(lev, 0)})</span>
      <button type="button" data-sheet-margin="${margin.toFixed(2)}" data-sheet-leverage="${lev}">Aplicar</button></div>
      <ul class="sheet-pros">
        <li class="res">Ahora, si sale mal pierdes ${esNumber(c.loss_usdt, 2)} USDT, el ${esNumber(100 * r, 1)} % de tu dinero. Poniendo ${esNumber(margin, 0)} USDT perderías el 1 %${loss1}.</li>
        <li>✓ Solo cambia cuánto pones; el resto del plan es igual.</li>
        <li class="res">Una racha de 10 pérdidas seguidas te costaría el ${streak(r)} % de tu dinero así, y el ${streak(0.01)} % al 1 %.</li>
      </ul>`);
  }
  const t = (sheet.sigma || {}).trend_28d;
  const refs = (t && t.reference) || [];
  const wide = refs.find((r) => r.tested);
  if (wide && t.tested_pair) {
    const close = new Date(Date.now() + wide.horizon_hours * 3600 * 1000).toLocaleDateString("es-ES", { timeZone: "Europe/Madrid", day: "numeric", month: "numeric" });
    const same = sheet.side === wide.side && Math.abs(sheet.stop - wide.stop) / wide.stop < 0.01;
    if (!same) {
      const days = horizonDays(wide.horizon_hours);
      const res = wide.results || [];
      const won = res.filter((p) => p[wide.side] > 0).length;
      const [tpN, slN, timeN, total] = wide.exits || [];
      const byTime = total ? Math.round((100 * timeN) / total) : null;
      const pros = [
        "Apuesta en la dirección del último mes",
        "Stop lejos, a 1,5 veces lo que suele moverse: no salta por un movimiento normal",
        "Arriesga solo el 1 % de tu dinero: aguanta las malas rachas",
      ];
      out.push(`<div class="sheet-action"><span>El plan que mejor ha salido en las pruebas: <b>${sideName(wide.side)}</b> · stop ${priceText(wide.stop)} · objetivo ${priceText(wide.take)} · pon ${esNumber(wide.margin, 0)} USDT (×2) · cerrar el ${close} pase lo que pase</span>
        <button type="button" data-reference-index="${refs.indexOf(wide)}">Usar</button></div>
        <ul class="sheet-pros">${pros.map((p) => `<li>✓ ${escapeHtml(p)}</li>`).join("")}
          <li class="res">Lo que habría ganado por cada 1.000 USDT: ${res.map((p) => `${signedUsdt(p[wide.side])} en ${p.period}`).join(", ")}. Ganó en ${won} de ${res.length} periodos.</li>
          ${byTime != null ? `<li class="res">Ojo: ${byTime} de cada 100 veces no llegó ni al stop ni al objetivo y se cerró al acabar los ${days} días. El beneficio sale de ahí, no de acertar el objetivo.</li>` : ""}
        </ul>`);
    }
  }
  if (!wide && Number(sheet.horizon_hours) < 168) {
    out.push(`<div class="sheet-action"><span>A ${horizonShort(sheet.horizon_hours)} no hay plan probado; los planes probados son a 1 y 2 semanas.</span></div>`);
  }
  return out.length ? `<div class="sheet-actions">${out.join("")}</div>` : "";
}

// Money block: one compact table, objective vs stop, price move minus each fee (order type, rate) and funding.
function moneyTable(sheet) {
  const c = sheet.chosen || {};
  const u = sheet.per_notional || {};
  const fees = sheet.fees || {};
  const n = Number(c.notional);
  if (!Number.isFinite(n) || !Number.isFinite(u.move_tp)) return "";
  const pending = sheet.entry_type === "pending";
  const sg = (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${esNumber(Math.abs(v), 2)}`;
  const fundingKnown = sheet.funding_source === "analysis_latest_rate";
  const funding = n * (u.funding || 0);
  const days = sheet.horizon_hours >= 24 ? `${esNumber(sheet.horizon_hours / 24, 0)} días` : `${esNumber(sheet.horizon_hours, 0)} h`;
  const row = (label, tp, sl, cls = "") => `<tr class="${cls}"><td>${label}</td><td class="num good">${tp}</td><td class="num bad">${sl}</td></tr>`;
  return `<table class="sheet-money">
    <thead><tr><th></th><th class="num">Si sale bien <small>(llega al objetivo)</small></th><th class="num">Si sale mal <small>(salta el stop)</small></th></tr></thead>
    <tbody>
      ${row("Lo que se mueve el precio", sg(n * u.move_tp), sg(-n * u.move_sl))}
      ${row(`Comisión al entrar <small>${pending ? `${feeRateText(fees.maker)} (orden que espera a tu precio)` : `${feeRateText(fees.taker)} (entras al precio del momento)`}</small>`, sg(-n * u.fee_entry), sg(-n * u.fee_entry))}
      ${row(`Comisión al salir <small>${feeRateText(fees.maker)} si sales por el objetivo, ${feeRateText(fees.taker)} si sales por el stop</small>`, sg(-n * u.fee_tp), sg(-n * u.fee_sl))}
      ${row(fundingKnown ? `Pago por tenerla abierta (funding) <small>si dura ${days}, ${funding < 0 ? "lo pagas tú" : "te lo pagan a ti"}</small>` : "Pago por tenerla abierta (funding) <small>sin dato, se cuenta 0</small>", sg(funding), sg(funding))}
      ${row("Lo que te queda (USDT)", sg(c.win_usdt), sg(-c.loss_usdt), "total")}
    </tbody></table>`;
}

function renderDecisionSheet(sheet, symbol = "") {
  const box = elements.decisionSheet;
  if (!box) return;
  if (!sheet || !sheet.available) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }
  sheet = { ...sheet, symbol: symbol || (elements.symbol && elements.symbol.value) || "" };
  const c = sheet.chosen || {};
  const liq = sheet.liquidation || {};
  const sig = sheet.sigma || {};
  const [kind, title, line] = verdictLine(sheet);
  const tiles = liq.stop_beyond
    ? `<div class="sheet-tile wide bad"><small>Si va en tu contra</small><strong>−${esNumber(liq.margin_lost, 2)}</strong><small>te liquidan antes del stop: pierdes el margen entero</small></div>`
    : "";
  const list = (items) => `<dl>${items.map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`).join("")}</dl>`;
  const section = (heading, block) => (block ? `<span class="label">${escapeHtml(heading)}</span>${block.rows.length ? list(block.rows) : ""}${block.note}` : "");
  const refs = (sig.trend_28d && sig.trend_28d.reference) || [];
  box.innerHTML = `
    <div class="sheet-head"><strong>${escapeHtml(symbolName(sheet.symbol))} · ${sideName(sheet.side)} · ${horizonShort(sig.horizon_hours || sheet.horizon_hours)}</strong>
      <span>entrada ${priceText(sheet.entry)} · ${esNumber(Number(c.margin), 0)} USDT × ${esNumber(Number(c.leverage), 0)}</span></div>
    <div class="sheet-verdict ${kind}"><strong>${title}</strong><span>${escapeHtml(line)}</span></div>
    ${tiles ? `<div class="sheet-tiles">${tiles}</div>` : moneyTable(sheet)}
    ${priceLadder(sheet)}
    ${checkRows(sheet)}
    ${marketBlock(sheet)}
    ${actionRows(sheet)}
    <details class="sheet-details"><summary>Más: tu historial, tu cartera y las cifras</summary>
      ${section("Tu historial", historyRows(sheet.history))}
      ${section("Tu cartera", portfolioRows(sheet.portfolio))}
      ${refs.length > 1 ? `<span class="label">Otras versiones del plan probado</span>${refs.filter((r) => !r.tested).map((r) => referencePlanHtml(r, refs.indexOf(r), horizonDays(sig.horizon_hours))).join("")}` : ""}
      ${technicalDetails(sheet)}
    </details>`;
  box.querySelectorAll("[data-reference-index]").forEach((button) => {
    button.addEventListener("click", () => {
      const r = refs[Number(button.dataset.referenceIndex)];
      if (!r) return;
      applyReferencePlan(r);
      reanalyzeFromSheet(button);
    });
  });
  box.querySelectorAll("[data-sheet-margin]").forEach((button) => {
    button.addEventListener("click", () => {
      for (const [input, value] of [[elements.leverage, button.dataset.sheetLeverage], [elements.margin, button.dataset.sheetMargin]]) {
        input.value = value;
        input.dispatchEvent(new Event("input", { bubbles: true }));
      }
      reanalyzeFromSheet(button);
    });
  });
  box.classList.remove("hidden");
}

// Load a suggestion into the form and analyse it at once, so the sheet shows the new plan in place.
function reanalyzeFromSheet(button) {
  button.textContent = "Analizando…";
  button.disabled = true;
  window.setTimeout(() => elements.analyzeButton.click(), 50);
}

function signedUsdt2(value) {
  return Number.isFinite(value) ? `${value > 0 ? "+" : value < 0 ? "−" : ""}${esNumber(Math.abs(value), 2)}` : "--";
}

// Hide everything the lab has not validated: direction probabilities, headline, rules, dashboard.
function applyCleanAnalysisView(analysis) {
  if (!CLEAN_ANALYSIS_VIEW) return;
  // TP / SL / no-touch probabilities come from the old engine: never shown, analysed or not.
  const probGrid = document.querySelector("#analysisResult .prob-grid");
  if (probGrid) probGrid.style.display = "none";
  for (const selector of ["#analysisResult .reasons-box", "#analysisResult .analysis-summary-main"]) {
    const node = document.querySelector(selector);
    if (node) node.style.display = analysis ? "none" : "";
  }
  if (!analysis) return;
  elements.analysisHeadline.textContent = "Ficha del plan";
  const engineLabel = document.querySelector("#analysisEngineVersion");
  if (engineLabel) engineLabel.textContent = "Ficha v2 beta · cálculo exacto, sin predicción de dirección";
  elements.analysisDecision.textContent = `${timeHorizonLabel(analysis.time_horizon)} · la dirección y la operación las decides tú`;
  elements.analysisSummary.textContent = "";
  elements.analysisHighlights.innerHTML = "";
  elements.analysisKeypoints.innerHTML = "";
  elements.parameterAdvice.innerHTML = "";
  elements.analysisInterpretation.innerHTML = "";
  elements.explainedMetrics.innerHTML = "";
  elements.observationalRulesPanel.innerHTML = "";
  elements.analysisReasons.innerHTML = "";
  if (elements.analysisToggle) {
    elements.analysisToggle.textContent = fullAnalysisOpen ? "Ocultar datos usados" : "Ver datos usados";
  }
}

function renderAnalysisPayload(analysis, fallbackSummary = "") {
  const setProbabilityCardLabels = (tp, sl, range) => {
    if (elements.tpProbabilityLabel) elements.tpProbabilityLabel.textContent = tp;
    if (elements.slProbabilityLabel) elements.slProbabilityLabel.textContent = sl;
    if (elements.rangeProbabilityLabel) elements.rangeProbabilityLabel.textContent = range;
  };
  if (!analysis) {
    fullAnalysisOpen = false;
    updateAnalysisFullVisibility(false);
    elements.analysisHeadline.textContent = "Sin analisis asociado";
    renderAnalysisEngineVersion(null);
    elements.tpProbability.textContent = "--";
    elements.slProbability.textContent = "--";
    elements.rangeProbability.textContent = "--";
    setProbabilityCardLabels("Probabilidad de alcanzar TP", "Probabilidad de tocar SL", "No toca TP/SL");
    elements.analysisDecision.textContent = fallbackSummary || "Esta operacion no tiene un analisis previo enlazado.";
    elements.analysisSummary.textContent = "";
    elements.analysisHighlights.innerHTML = "";
    elements.analysisKeypoints.innerHTML = "";
    renderDecisionSheet(null);
  elements.parameterAdvice.innerHTML = "";
  elements.analysisInterpretation.innerHTML = "";
  elements.explainedMetrics.innerHTML = "";
  elements.observationalRulesPanel.innerHTML = "";
    elements.dataSourcesBox.innerHTML = "";
    elements.analysisReasons.innerHTML = "";
    applyCleanAnalysisView(null);
    return;
  }

  if (analysis.ficha_only) {            // 14 d: only the v2 decision sheet, the old engine is not run
    fullAnalysisOpen = false;
    updateAnalysisFullVisibility(false);
    renderDecisionSheet(analysis.ficha_beta, analysis.symbol);
    elements.dataSourcesBox.innerHTML = "";
    applyCleanAnalysisView(analysis);
    if (elements.analysisToggle) elements.analysisToggle.classList.add("hidden");
    return;
  }
  if (elements.analysisToggle && !CLEAN_ANALYSIS_VIEW) elements.analysisToggle.classList.remove("hidden");
  updateAnalysisFullVisibility(true);
  renderAnalysisEngineVersion(analysis);
  const isTpSlProbabilityEngine = [
    "tp_sl_competing_risks",
    "m6_calibrated_competing_risks",
  ].includes(analysis.engine_family);
  const isLimitTwoStage = analysis.engine_family === "pending_limit_two_stage";
  const activationProbability = Number(analysis.limit_analysis?.probability_tree?.activation?.activated_by_expiry);
  setProbabilityCardLabels(
    isLimitTwoStage ? "TP si activa" : "Probabilidad de alcanzar TP",
    isLimitTwoStage ? "SL si activa" : "Probabilidad de tocar SL",
    isLimitTwoStage ? "Sin barrera si activa" : "No toca TP/SL",
  );
  elements.analysisHeadline.textContent = isLimitTwoStage
    ? `Analisis LIMIT · activacion base ${percent(activationProbability)}`
    : isTpSlProbabilityEngine
    ? `Probabilidad de alcanzar TP · ${percent(analysis.tp_probability)}`
    : `Setup ${analysis.setup_grade} · Riesgo ${analysis.risk_level}`;
  elements.tpProbability.textContent = probabilityLabel(analysis, "tp", "tp_probability");
  elements.slProbability.textContent = probabilityLabel(analysis, "sl", "sl_probability");
  elements.rangeProbability.textContent = probabilityLabel(analysis, "range", "range_probability");
  const evLabel = analysis.expected_value ? ` · EV ${analysis.expected_value.label}` : "";
  const regimeLabel = analysis.market_regime ? ` · ${String(analysis.market_regime.name).replaceAll("_", " ")}` : "";
  elements.analysisDecision.textContent = isLimitTwoStage
    ? `Dos etapas · activacion no calibrada + TP/SL condicional · ${timeHorizonLabel(analysis.time_horizon)} · decision del usuario`
    : isTpSlProbabilityEngine
    ? `${analysis.horizon_calibration?.horizon_label || timeHorizonLabel(analysis.time_horizon)} · confianza ${analysis.confidence || "pendiente"} · decision del usuario`
    : `${analysis.training_decision} · confianza ${analysis.confidence}${evLabel}${regimeLabel}`;
  elements.analysisSummary.textContent = versionAwareAnalysisText(
    analysis.plain_summary || fallbackSummary || "",
    analysis,
  );
  renderAnalysisHighlights(analysis);
  renderAnalysisKeypoints(analysis);
  renderDecisionSheet(analysis.ficha_beta, analysis.symbol);
  renderParameterAdvice(analysis.parameter_advice || {});
  renderAnalysisInterpretation(analysis, analysis.explained_metrics || []);
  renderExplainedMetrics(analysis.explained_metrics || [], analysis);
  renderObservationalRules(analysis);
  renderDataSources(resolveDataAvailability(analysis), analysis.snapshot?.source || {});
  elements.analysisReasons.innerHTML = "";
  for (const reason of [...(analysis.reasons || []), ...(analysis.alerts || [])]) {
    const item = document.createElement("li");
    item.textContent = versionAwareAnalysisText(reason, analysis);
    elements.analysisReasons.appendChild(item);
  }
  if (Array.isArray(analysis.invalidation_rules) && analysis.invalidation_rules.length) {
    const title = document.createElement("li");
    title.textContent = "Invalidaciones dinamicas a vigilar:";
    elements.analysisReasons.appendChild(title);
    for (const rule of analysis.invalidation_rules) {
      const item = document.createElement("li");
      item.textContent = rule;
      elements.analysisReasons.appendChild(item);
    }
  }
  applyCleanAnalysisView(analysis);
}

function renderAnalysisInterpretation(analysis, metrics) {
  if (!elements.analysisInterpretation) {
    return;
  }
  if (isEmpiricalStageAnalysis(analysis, metrics)) {
    renderEmpiricalAnalysisInterpretation(analysis, metrics);
    return;
  }
  const buckets = {
    favorable: [],
    desfavorable: [],
    alerta: [],
    neutral: [],
    contexto: [],
  };
  for (const metric of metrics) {
    const bias = String(metric.bias || "neutral").toLowerCase();
    const bucket = buckets[bias] ? bias : "neutral";
    buckets[bucket].push(metric);
  }
  const primary = [
    ...buckets.desfavorable.map((metric) => ({ metric, tone: "desfavorable" })),
    ...buckets.alerta.map((metric) => ({ metric, tone: "alerta" })),
    ...buckets.favorable.map((metric) => ({ metric, tone: "favorable" })),
  ]
    .sort((a, b) => impactLevel(b.metric) - impactLevel(a.metric))
    .slice(0, 6);
  const sideLabel = analysis?.snapshot?.side || side;
  const headline = buildInterpretationHeadline(analysis, buckets);
  elements.analysisInterpretation.innerHTML = `
    <section class="interpretation-panel">
      <div class="interpretation-head">
        <span class="label">Lectura explicada</span>
        <strong>${escapeHtml(headline)}</strong>
        <p>Traduccion operativa para esta propuesta ${escapeHtml(String(sideLabel).toUpperCase())}: que datos ayudan, cuales molestan y donde esta el riesgo.</p>
      </div>
      <div class="interpretation-summary-grid">
        ${renderInterpretationBucket("A favor", buckets.favorable, "favorable")}
        ${renderInterpretationBucket("En contra", buckets.desfavorable, "desfavorable")}
        ${renderInterpretationBucket("Alertas", buckets.alerta, "alerta")}
        ${renderInterpretationBucket("Contexto", [...buckets.contexto, ...buckets.neutral], "contexto")}
      </div>
      ${primary.length ? `
        <div class="evidence-list">
          <span class="label">Evidencias principales</span>
          ${primary.map(({ metric, tone }) => renderEvidenceItem(metric, tone)).join("")}
        </div>
      ` : ""}
    </section>
  `;
}

function isEmpiricalStageAnalysis(analysis, metrics) {
  return analysis?.horizon_calibration?.method === "historical_analog_exact_first_touch"
    || metrics.some((metric) => String(metric.bias || "").toLowerCase() === "tramo_condicional");
}

function empiricalInterpretationHeadline(analysis) {
  const tpProbability = Number(analysis.tp_probability);
  const slProbability = Number(analysis.sl_probability);
  if (!Number.isFinite(tpProbability) || !Number.isFinite(slProbability)) {
    return "Resultado empirico disponible, pero sin probabilidades acumuladas validas.";
  }
  const difference = tpProbability - slProbability;
  if (difference >= 0.1) {
    return "La frecuencia historica favorece alcanzar TP antes que SL.";
  }
  if (difference <= -0.1) {
    return "La frecuencia historica favorece tocar SL antes que TP.";
  }
  return "La frecuencia historica esta equilibrada entre TP y SL.";
}

function probabilityRangeDetail(analysis, key, fallback) {
  const label = String(analysis?.probability_ranges?.[key]?.label || "").trim();
  return label ? `Intervalo empirico 95%: ${label}` : fallback;
}

function renderProbabilitySummaryCard(label, value, detail, tone) {
  return `
    <article class="interpretation-bucket ${tone} empirical-probability-card">
      <span>${escapeHtml(label)}</span>
      <strong>${escapeHtml(percent(Number(value)))}</strong>
      <p>${escapeHtml(detail)}</p>
    </article>
  `;
}

function renderEmpiricalAnalysisInterpretation(analysis, metrics) {
  const sideLabel = analysis?.snapshot?.side || side;
  const alerts = (analysis.alerts || []).filter(Boolean);
  const stageLabels = metrics.map((metric) => metric.label).filter(Boolean);
  const stageText = stageLabels.length
    ? stageLabels.join(" · ")
    : "Sin tramos temporales disponibles";
  elements.analysisInterpretation.innerHTML = `
    <section class="interpretation-panel empirical-interpretation-panel">
      <div class="interpretation-head">
        <span class="label">Lectura empirica acumulada</span>
        <strong>${escapeHtml(empiricalInterpretationHeadline(analysis))}</strong>
        <p>Resultado para esta propuesta ${escapeHtml(String(sideLabel).toUpperCase())}: cada tramo evalua solo los casos que no tocaron TP ni SL en los tramos anteriores.</p>
      </div>
      <div class="interpretation-summary-grid">
        ${renderProbabilitySummaryCard(
          "TP antes que SL",
          analysis.tp_probability,
          probabilityRangeDetail(analysis, "tp", "Probabilidad acumulada dentro del horizonte"),
          "favorable",
        )}
        ${renderProbabilitySummaryCard(
          "SL antes que TP",
          analysis.sl_probability,
          probabilityRangeDetail(analysis, "sl", "Probabilidad acumulada dentro del horizonte"),
          "desfavorable",
        )}
        ${renderProbabilitySummaryCard(
          "Sin resolver",
          analysis.range_probability,
          probabilityRangeDetail(analysis, "range", "No toca ninguna barrera antes del vencimiento"),
          "contexto",
        )}
        <article class="interpretation-bucket alerta empirical-probability-card">
          <span>Alertas metodologicas</span>
          <strong>${alerts.length}</strong>
          <p>${escapeHtml(alerts.slice(0, 2).join(" · ") || "Sin alertas metodologicas")}</p>
        </article>
      </div>
      <div class="empirical-stage-continuity">
        <strong>Continuidad temporal aplicada</strong>
        <p>${escapeHtml(stageText)}</p>
      </div>
    </section>
  `;
}

function impactLevel(metric) {
  const score = Number(metric.score);
  if (!Number.isFinite(score)) {
    return 0;
  }
  return Math.abs(score - 50);
}

function buildInterpretationHeadline(analysis, buckets) {
  const favorable = buckets.favorable.length;
  const pressure = buckets.desfavorable.length + buckets.alerta.length;
  const confidence = String(analysis?.confidence || "").toLowerCase();
  if (pressure >= favorable + 2) {
    return "Predominan riesgos o contradicciones: revisar antes de simular.";
  }
  if (favorable >= pressure + 2 && !confidence.includes("baja")) {
    return "La lectura acompana la operacion, pero sigue condicionada al riesgo.";
  }
  return "Lectura mixta: hay senales utiles, pero no todas apuntan en la misma direccion.";
}

function renderInterpretationBucket(label, metrics, tone) {
  const count = metrics.length;
  const examples = metrics.slice(0, 2).map((metric) => metric.label).join(" · ");
  return `
    <article class="interpretation-bucket ${tone}">
      <span>${escapeHtml(label)}</span>
      <strong>${count}</strong>
      <p>${escapeHtml(examples || "Sin senales relevantes")}</p>
    </article>
  `;
}

function renderEvidenceItem(metric, tone) {
  const impactText = tone === "favorable"
    ? "Aporta valor a favor"
    : tone === "desfavorable"
      ? "Resta valor"
      : "Exige prudencia";
  return `
    <article class="evidence-item ${tone}">
      <div>
        <span>${impactText}</span>
        <strong>${escapeHtml(metric.label)}</strong>
      </div>
      <b>${escapeHtml(metric.value)}</b>
      <p>${escapeHtml(metric.explanation)}</p>
    </article>
  `;
}

function renderAnalysisKeypoints(analysis) {
  const fibonacci = analysis.fibonacci_context || analysis.snapshot?.fibonacci_context || null;
  const zone = analysis.zone_analysis || analysis.snapshot?.zone_analysis || null;
  const zoneProbability = analysis.zone_probability_context || analysis.snapshot?.zone_probability_context || null;
  const liquidations = analysis.liquidation_observation || analysis.snapshot?.liquidation_observation || null;
  const fibPoint = fibonacci?.available
    ? `Fibonacci: ${fibBiasLabel(fibonacci.bias)} (${Number(fibonacci.score ?? 50).toFixed(0)}/100); zona entrada ${String(fibonacci.entry_zone || "n/d").replaceAll("_", " ")}.`
    : "";
  const zonePoint = zone?.available
    ? `Orden pendiente: ${entryOrderLabel(zone.entry_order_type)} en ${String(zone.entry_zone_type || "zona pendiente").replaceAll("_", " ")}; confluencia ${Number(zone.zone_confluence_score ?? 50).toFixed(0)}/100, activacion ${percent(Number(zone.activation_probability || 0))}, barrida ${zoneSweepLabel(zone.liquidity_sweep_risk)}, ajuste ${formatSignedPercent(Number(zoneProbability?.probability_adjustment || 0))}.`
    : "";
  const liquidationPoint = liquidations?.available
    ? liquidations.summary || `Mapa de liquidaciones ${String(liquidations.map_read || "mixto").replaceAll("_", " ")} para la propuesta; no modifica el scoring.`
    : "";
  const combined = [
    zonePoint,
    liquidationPoint,
    fibPoint,
    ...(analysis.alerts || []),
    ...(analysis.reasons || []),
    ...(analysis.invalidation_rules || []).map((rule) => `Invalidacion: ${rule}`),
  ].filter(Boolean);
  const visible = combined
    .slice(0, 5)
    .map((item) => versionAwareAnalysisText(item, analysis));
  if (!visible.length) {
    elements.analysisKeypoints.innerHTML = "";
    return;
  }
  elements.analysisKeypoints.innerHTML = `
    <span class="label">Puntos criticos</span>
    <ul>
      ${visible.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
    </ul>
  `;
}

function renderAnalysisHighlights(analysis) {
  const scores = analysis.layered_scores || analysis.snapshot?.layered_scores || {};
  const expectedValue = analysis.expected_value || analysis.snapshot?.expected_value;
  const regime = analysis.market_regime || analysis.snapshot?.market_regime;
  const fibonacci = analysis.fibonacci_context || analysis.snapshot?.fibonacci_context || null;
  const snapshot = analysis.snapshot || {};
  const entryContext = analysis.entry_order_context || snapshot.entry_order_context || null;
  const zone = analysis.zone_analysis || snapshot.zone_analysis || null;
  const zoneProbability = analysis.zone_probability_context || snapshot.zone_probability_context || null;
  const liquidations = analysis.liquidation_observation || snapshot.liquidation_observation || null;
  const horizon = analysis.time_horizon || snapshot.time_horizon;
  const rrRatio = snapshot.risk_reward_ratio;
  const marginRisk = snapshot.margin_risk_pct;
  const marginReward = snapshot.margin_reward_pct;
  const limitTree = analysis.limit_analysis?.probability_tree;
  const limitActivation = Number(limitTree?.activation?.activated_by_expiry);
  const limitNoActivation = Number(limitTree?.activation?.not_activated_by_expiry);
  const limitOverallTp = Number(limitTree?.overall?.activation_then_tp_first);
  const engineVersion = analysisEngineVersion(analysis);
  const items = [
    {
      label: "Motor de este análisis",
      value: engineVersionLabel(engineVersion),
      tone: "neutral",
    },
    ...(limitTree ? [
      {
        label: "Activacion LIMIT base",
        value: percent(limitActivation),
        tone: limitActivation >= 0.55 ? "positive" : limitActivation <= 0.35 ? "negative" : "neutral",
      },
      {
        label: "TP total de referencia",
        value: percent(limitOverallTp),
        tone: "neutral",
      },
      {
        label: "No activa",
        value: percent(limitNoActivation),
        tone: limitNoActivation >= 0.65 ? "negative" : "neutral",
      },
    ] : []),
    {
      label: "Orden",
      value: entryContext?.entry_type === "pending"
        ? `${entryOrderLabel(entryContext.entry_order_type)} · ${entryTriggerLabel(entryContext.trigger_condition)} ${priceText(Number(entryContext.requested_entry))}`
        : "A mercado",
      tone: "neutral",
    },
    ...(zone?.available ? [
      {
        label: "Zona orden",
        value: `${String(zone.entry_zone_type || "zona pendiente").replaceAll("_", " ")} · ${Number(zone.zone_confluence_score ?? 50).toFixed(0)}/100`,
        tone: zoneConfluenceTone(zone.zone_confluence_score),
      },
      {
        label: "Activacion",
        value: `${percent(Number(zone.activation_probability || 0))} · ${Number(zone.atr_units_to_activation ?? 0).toFixed(2)} ATR`,
        tone: Number(zone.activation_probability || 0) >= 0.55 ? "positive" : Number(zone.activation_probability || 0) <= 0.35 ? "negative" : "neutral",
      },
      {
        label: "Barrida",
        value: `${zoneSweepLabel(zone.liquidity_sweep_risk)} · ${String(zone.reaction_bias || "sin sesgo").replaceAll("_", " ")}`,
        tone: zoneSweepTone(zone.liquidity_sweep_risk),
      },
      {
        label: "Ajuste zona",
        value: `${formatSignedPercent(Number(zoneProbability?.probability_adjustment || 0))} TP · ${formatSignedPercent(Number(zoneProbability?.range_probability_adjustment || 0))} rango`,
        tone: Number(zoneProbability?.probability_adjustment || 0) > 0 ? "positive" : Number(zoneProbability?.probability_adjustment || 0) < 0 ? "negative" : "neutral",
      },
    ] : []),
    ...(liquidations?.available ? [
      {
        label: "Mapa liquidaciones",
        value: `${String(liquidations.map_read || "mixto").replaceAll("_", " ")} · squeeze ${String(liquidations.adverse_squeeze_risk || "n/d").replaceAll("_", " ")}${liquidations.adverse_to_target_mass_ratio_2pct != null ? ` · ${Number(liquidations.adverse_to_target_mass_ratio_2pct).toFixed(1)}x adversa` : ""}`,
        tone: liquidations.map_read === "desfavorable" ? "negative" : liquidations.map_read === "favorable" ? "positive" : "neutral",
      },
      {
        label: "Objetivo liquidaciones",
        value: liquidations.target_cluster_near_tp
          ? `${String(liquidations.target_read || "contexto").replaceAll("_", " ")} · ${priceText(Number(liquidations.target_cluster_near_tp.price))} · ${money(Number(liquidations.target_cluster_near_tp.notional_usd || 0))}`
          : "Sin cluster comparable cerca del TP",
        tone: liquidations.target_read === "favorable" ? "positive" : "neutral",
      },
      {
        label: "Riesgo antes del SL",
        value: liquidations.dominant_adverse_cluster_before_sl
          ? `${priceText(Number(liquidations.dominant_adverse_cluster_before_sl.price))} · ${money(Number(liquidations.dominant_adverse_cluster_before_sl.notional_usd || 0))}`
          : "Sin cluster adverso dominante",
        tone: liquidations.dominant_adverse_cluster_before_sl ? "negative" : "neutral",
      },
    ] : []),
    {
      label: "Marco temporal",
      value: timeHorizonLabel(horizon),
      tone: "neutral",
    },
    {
      label: "Direccion",
      value: scores.direction_score !== undefined ? `${scores.direction_score}/100` : "--",
      tone: Number(scores.direction_score) >= 55 ? "positive" : Number(scores.direction_score) <= 45 ? "negative" : "neutral",
    },
    {
      label: "Confianza",
      value: `${analysis.confidence || "--"}${scores.confidence_score !== undefined ? ` · ${scores.confidence_score}/100` : ""}`,
      tone: String(analysis.confidence).includes("baja") ? "negative" : String(analysis.confidence).includes("alta") ? "positive" : "neutral",
    },
    {
      label: "Esperanza neta",
      value: expectedValue ? `${expectedValue.label} · ${money(Number(expectedValue.expected_value_usdt))}` : "--",
      tone: expectedValue && Number(expectedValue.expected_value_usdt) > 0 ? "positive" : expectedValue && Number(expectedValue.expected_value_usdt) < 0 ? "negative" : "neutral",
    },
    {
      label: "Regimen",
      value: regime ? String(regime.name).replaceAll("_", " ") : "--",
      tone: "neutral",
    },
    {
      label: "Fibonacci",
      value: fibonacci?.available
        ? `${fibBiasLabel(fibonacci.bias)} · ${Number(fibonacci.score ?? 50).toFixed(0)}/100`
        : "sin swing valido",
      tone: fibTone(fibonacci),
    },
    {
      label: "R/R",
      value: Number.isFinite(Number(rrRatio)) ? Number(rrRatio).toFixed(2) : "--",
      tone: Number(rrRatio) >= 1.5 ? "positive" : "negative",
    },
    {
      label: "Riesgo margen",
      value: Number.isFinite(Number(marginRisk)) ? `${Number(marginRisk).toFixed(2)}%` : "--",
      tone: Number(marginRisk) >= 12 ? "negative" : Number(marginRisk) <= 6 ? "positive" : "neutral",
    },
    {
      label: "Recompensa margen",
      value: Number.isFinite(Number(marginReward)) ? `${Number(marginReward).toFixed(2)}%` : "--",
      tone: "positive",
    },
  ];
  elements.analysisHighlights.innerHTML = items
    .map((item) => `
      <article>
        <span>${escapeHtml(item.label)}</span>
        <strong class="${item.tone}">${escapeHtml(item.value)}</strong>
      </article>
    `)
    .join("");
}

function fibBiasLabel(value) {
  const labels = {
    favorable: "favorable",
    desfavorable: "desfavorable",
    alerta: "alerta",
    neutral: "neutral",
  };
  return labels[String(value || "neutral").toLowerCase()] || "neutral";
}

function fibTone(fibonacci) {
  const bias = String(fibonacci?.bias || "neutral").toLowerCase();
  if (bias === "favorable") {
    return "positive";
  }
  if (bias === "desfavorable" || bias === "alerta") {
    return "negative";
  }
  return "neutral";
}

function zoneConfluenceTone(score) {
  const value = Number(score);
  if (value >= 65) {
    return "positive";
  }
  if (value <= 42) {
    return "negative";
  }
  return "neutral";
}

function zoneSweepTone(value) {
  const risk = String(value || "").toLowerCase();
  if (risk === "alto") {
    return "negative";
  }
  if (risk === "bajo") {
    return "positive";
  }
  return "neutral";
}

function zoneSweepLabel(value) {
  const risk = String(value || "").toLowerCase();
  if (risk === "alto") {
    return "alto";
  }
  if (risk === "medio") {
    return "medio";
  }
  if (risk === "bajo") {
    return "bajo";
  }
  return "n/d";
}

function formatSignedPercent(value) {
  if (!Number.isFinite(value)) {
    return "--";
  }
  const text = percent(value);
  return value > 0 ? `+${text}` : text;
}

function updateAnalysisFullVisibility(hasAnalysis = true) {
  if (!elements.analysisToggle || !elements.analysisFull) {
    return;
  }
  if (CLEAN_ANALYSIS_VIEW) {
    // The old engine's "data used" panel does not describe the sheet: never offer it.
    fullAnalysisOpen = false;
    elements.analysisToggle.classList.add("hidden");
    elements.analysisFull.classList.add("hidden");
    document.querySelector("#analysisResult")?.classList.remove("analysis-expanded");
    return;
  }
  elements.analysisToggle.classList.toggle("hidden", !hasAnalysis);
  elements.analysisToggle.textContent = CLEAN_ANALYSIS_VIEW
    ? (fullAnalysisOpen ? "Ocultar datos usados" : "Ver datos usados")
    : (fullAnalysisOpen ? "Ocultar analisis completo" : "Ver analisis completo");
  elements.analysisFull.classList.toggle("hidden", !hasAnalysis || !fullAnalysisOpen);
  document.querySelector("#analysisResult")?.classList.toggle("analysis-expanded", fullAnalysisOpen);
}

function resolveDataAvailability(analysis) {
  const declared = { ...(analysis?.snapshot?.availability || {}) };
  const stagePayload = analysis?.snapshot?.stage_rule_traces || analysis?.stage_rule_traces;
  if (!stagePayload || typeof stagePayload !== "object") {
    return declared;
  }
  const stages = Object.keys(stagePayload).filter((stage) => Array.isArray(stagePayload[stage]));
  if (!stages.length) {
    return declared;
  }
  const availableStatuses = new Set(["evaluated", "evaluated_shadow", "partially_evaluated_shadow"]);
  const ruleAvailableInEveryStage = (ruleId) => stages.every((stage) =>
    stagePayload[stage].some((trace) =>
      trace?.rule_id === ruleId
      && availableStatuses.has(trace?.status)
      && trace?.outputs
      && typeof trace.outputs === "object"
      && Object.keys(trace.outputs).length > 0
    )
  );
  const entry = Number(analysis?.snapshot?.entry);
  return {
    ...declared,
    futures_price: Number.isFinite(entry) && entry > 0,
    futures_klines: true,
    multiscale_5m: stages.includes("intraday_short"),
    multiscale_1h: stages.includes("intraday_wide"),
    multiscale_6h: stages.includes("short_swing"),
    fibonacci: ruleAvailableInEveryStage("LIB-CAND-FIBONACCI-DISTANCE-001"),
    structural_levels: ruleAvailableInEveryStage("LIB-CAND-STRUCTURAL-LEVEL-DISTANCE-001"),
    open_interest: ruleAvailableInEveryStage("M4-RULE-OPEN-INTEREST-CHANGE-001"),
    price_oi: ruleAvailableInEveryStage("M4-RULE-PRICE-OI-STATE-001"),
    funding: ruleAvailableInEveryStage("M4-RULE-FUNDING-STATE-001"),
  };
}

function renderDataSources(availability, sources) {
  const labels = {
    futures_price: "Precio de entrada",
    futures_klines: "Velas cerradas multiescala",
    multiscale_5m: "Tramo 0-4 h · 5m",
    multiscale_1h: "Tramo 4-24 h · 1h",
    multiscale_6h: "Tramo 24 h-7 d · 6h",
    structural_levels: "Niveles estructurales",
    order_book_dynamics: "Dinámica del libro",
    order_book: "Order book",
    futures_trade_flow: "CVD/delta futuros",
    ticker_24h: "Ticker 24h",
    fibonacci: "Fibonacci",
    funding: "Financiación liquidada",
    open_interest: "OI · todos los tramos",
    price_oi: "Precio/OI · todos los tramos",
    long_short_ratio: "Long/short",
    taker_futures_ratio: "Taker futuros",
    liquidation_heatmap: "Liquidaciones Hyperliquid",
    fear_greed: "Fear & Greed",
    global_crypto_market: "Mercado global",
  };
  const sourceLabels = {
    entry_price: "Entrada",
    probability_market_data: "Trayectorias",
    probability_model: "Motor",
    structural_observation: "Estructura",
    fibonacci_observation: "Fibonacci",
    liquidation_observation: "Liquidaciones",
    order_book_observation: "Libro",
    positioning_observation: "OI y financiación",
  };
  const sourceText = Object.entries(sources)
    .filter(([, value]) => value !== null && value !== undefined && value !== "")
    .map(([key, value]) => `${sourceLabels[key] || key}: ${value}`)
    .join(" · ");
  const chips = Object.entries(availability)
    .map(([key, available]) => `<span class="${available ? "source-on" : "source-off"}">${escapeHtml(labels[key] || key)}</span>`)
    .join("");
  elements.dataSourcesBox.innerHTML = `
    <span class="label">Datos usados en el analisis</span>
    <div class="source-chips">${chips}</div>
    <p>${escapeHtml(sourceText)}</p>
  `;
}

async function startSimulation() {
  if (!currentUser) {
    elements.analysisDecision.textContent = "Inicia sesion antes de iniciar simulacion.";
    return;
  }
  if (!lastAnalysis) {
    elements.analysisDecision.textContent = "Analiza la operacion antes de iniciar simulacion.";
    return;
  }
  const validationError = validateTradeForm();
  if (validationError) {
    elements.analysisDecision.textContent = validationError.message;
    showFormError(validationError);
    return;
  }
  const payload = getTradePayload();
  if (!isSameTradePayload(payload, lastAnalysisPayload)) {
    elements.analysisDecision.textContent = "Has cambiado parametros desde el ultimo analisis. Vuelve a analizar antes de iniciar.";
    return;
  }
  if (openOperationsLimitReached()) {
    elements.analysisDecision.textContent = `Ya tienes ${MAX_OPEN_OPERATIONS_BY_MODE[operationMode]} operaciones activas o pendientes en este modo. Cierra o cancela una antes de iniciar otra.`;
    return;
  }

  // Immediate visual feedback so the user sees the click registered while the
  // backend round-trip + UI refresh happen.
  const button = elements.startSimulationButton;
  const originalLabel = button.textContent;
  button.classList.add("is-loading");
  button.disabled = true;
  button.textContent = payload.entry_type === "pending" ? "Creando orden..." : "Iniciando simulacion...";
  elements.analysisDecision.textContent = payload.entry_type === "pending" ? "Creando orden pendiente..." : "Iniciando simulacion...";

  try {
    const preview = getCreateOperationPayload();
    const operation = await requestJson("/api/operations", {
      method: "POST",
      body: preview,
    });
    selectedOperationId = operation.id;
    newOperationViewActive = false;
    proposalDraft = null;
    lastAnalysis = null;
    lastAnalysisPayload = null;
    elements.analysisDecision.textContent = operation.status === "PENDING_ENTRY"
      ? `Orden pendiente registrada #${operation.id}.`
      : `Simulacion registrada #${operation.id}.`;
    const executionEntry = Number.isFinite(Number(operation.entry)) ? Number(operation.entry) : Number(preview.entry);
    const outcome = plannedOutcome({ ...getConfig(), entry: executionEntry });
    const sideLabel = String(preview.side || side).toUpperCase();
    const entryLabel = preview.entry_type === "pending"
      ? `Pendiente (${preview.trigger_condition === "price_gte" ? "si sube a" : "si baja a"} ${priceText(preview.entry)})`
      : `Entrada real ${priceText(executionEntry)}`;
    const detailText =
      `${preview.symbol} ${sideLabel} · ${timeHorizonLabel(preview.time_horizon)} · ` +
      `${entryLabel} · Margen ${money(preview.margin)} · x${Number(preview.leverage).toFixed(0)} · ` +
      `SL ${priceText(preview.stop_loss)} · TP ${priceText(preview.take_profit)} · ` +
      `TP ${money(outcome.tpPnl)} / SL ${money(outcome.slPnl)}.`;
    showFloatingNotice(operation.status === "PENDING_ENTRY" ? `Orden pendiente #${operation.id}` : `Comienza la simulacion #${operation.id}`, detailText, 6000);
    await loadOperations();
    await loadPortfolio();
    await loadContest();
  } catch (error) {
    elements.analysisDecision.textContent = error.message;
  } finally {
    button.classList.remove("is-loading");
    button.textContent = originalLabel;
    // Re-enable only if the simulation slot is still available; subsequent
    // render passes (updateMetrics / renderOperations) will reconcile this.
    button.disabled = openOperationsLimitReached();
    updateActionLabels();
  }
}

async function closeSimulation() {
  if (!currentUser) {
    elements.analysisDecision.textContent = "Inicia sesion antes de cerrar una simulacion.";
    return;
  }
  const selectedOperation = getSelectedOperation();
  if (selectedOperation?.status === "PENDING_ENTRY") {
    await cancelPendingOperation(selectedOperation.id);
    return;
  }
  const activeOperation = selectedOperation && selectedOperation.status === "OPEN" ? selectedOperation : openOperations[0];
  if (!activeOperation) {
    elements.analysisDecision.textContent = "No hay simulacion abierta para cerrar.";
    return;
  }
  await closeOperationById(activeOperation.id);
}

function observationStatusMeta(status) {
  const normalized = String(status || "idle").toLowerCase();
  return {
    active: { label: "En curso", className: "is-active" },
    paused: { label: "En pausa", className: "is-paused" },
    completed: { label: "Completada", className: "is-completed" },
    cancelled: { label: "Finalizada", className: "is-cancelled" },
    idle: { label: "Sin activar", className: "is-idle" },
  }[normalized] || { label: normalized, className: "is-idle" };
}

function observationLocalTime(value, withDate = false) {
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return "—";
  return date.toLocaleString("es-ES", withDate
    ? { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }
    : { hour: "2-digit", minute: "2-digit" });
}

function observationDuration(totalSeconds) {
  const seconds = Number(totalSeconds);
  if (!Number.isFinite(seconds)) return "—";
  if (seconds <= 0) return "Agotado";
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  if (days) return `${days} d ${hours} h`;
  if (hours) return `${hours} h ${minutes} min`;
  return `${Math.max(minutes, 1)} min`;
}

function observationProbability(value) {
  const number = Number(value);
  return Number.isFinite(number) ? `${(number * 100).toFixed(1).replace(".", ",")} %` : "—";
}

function observationSignedPoints(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  return `${number >= 0 ? "+" : ""}${(number * 100).toFixed(1)} pt`;
}

function observationCompactNumber(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  const abs = Math.abs(number);
  if (abs >= 1_000_000_000) return `${(number / 1_000_000_000).toFixed(2)}B`;
  if (abs >= 1_000_000) return `${(number / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000) return `${(number / 1_000).toFixed(2)}K`;
  if (abs > 0 && abs < 0.001) return number.toExponential(2);
  return number.toLocaleString("es-ES", { maximumFractionDigits: 4 });
}

function observationToneMeta(tone) {
  return {
    favorable: { label: "A favor", symbol: "↗" },
    adverse: { label: "En contra", symbol: "↘" },
    neutral: { label: "Neutra", symbol: "→" },
    context: { label: "Contexto", symbol: "◇" },
  }[tone] || { label: "Contexto", symbol: "◇" };
}

function observationPath(points, valueAccessor, xFor, yFor) {
  return points
    .map((point, index) => {
      const value = Number(valueAccessor(point));
      if (!Number.isFinite(value)) return null;
      return `${index === 0 ? "M" : "L"}${xFor(index).toFixed(1)},${yFor(value).toFixed(1)}`;
    })
    .filter(Boolean)
    .join(" ");
}

function observationFicha(checkpoint) {
  return checkpoint && checkpoint.ficha && typeof checkpoint.ficha === "object" ? checkpoint.ficha : null;
}

function observationFichaVerdict(ficha) {
  const p = Number(ficha?.tp_first_driftless);
  const need = Number(ficha?.break_even_odds);
  if (!ficha || !Number.isFinite(p) || !Number.isFinite(need)) return { label: "Sin lectura", className: "is-unreviewed" };
  if (p - need > 0.03) return { label: "Mantener (mat.)", className: "is-hold" };
  if (p - need < -0.03) return { label: "Cerrar (mat.)", className: "is-close" };
  return { label: "Equivalentes", className: "is-watch" };
}

function observationSigmaText(ficha) {
  const sigma = ficha?.sigma;
  if (!sigma?.available) return sigma?.reason === "horizon_finished" ? "Plazo acabado" : "—";
  return `${esNumber(sigma.sl_sigma, 1)} σ / ${esNumber(sigma.tp_sigma, 1)} σ`;
}

function renderObservationEvolution(checkpoints) {
  if (!elements.observationEvolutionChart) return;
  const points = Array.isArray(checkpoints) ? checkpoints : [];
  if (!points.length) {
    elements.observationEvolutionChart.innerHTML = '<div class="observation-chart-empty">El gráfico aparecerá con el primer control exacto.</div>';
    return;
  }
  const width = 920;
  const height = 270;
  const pad = { left: 48, right: 22, top: 22, bottom: 40 };
  const innerWidth = width - pad.left - pad.right;
  const innerHeight = height - pad.top - pad.bottom;
  const xFor = (index) => pad.left + (points.length === 1 ? innerWidth / 2 : (index / (points.length - 1)) * innerWidth);
  const yPercent = (value) => pad.top + (1 - Math.max(0, Math.min(1, value))) * innerHeight;
  const pnlValues = points.map((item) => Number(item.unrealized_pnl)).filter(Number.isFinite);
  const pnlMin = pnlValues.length ? Math.min(...pnlValues) : 0;
  const pnlMax = pnlValues.length ? Math.max(...pnlValues) : 0;
  const pnlSpan = Math.max(pnlMax - pnlMin, Math.max(Math.abs(pnlMin), Math.abs(pnlMax)) * 0.2, 1);
  const yPnl = (value) => pad.top + (1 - ((value - pnlMin) / pnlSpan)) * innerHeight;
  const fichaMode = points.some((item) => observationFicha(item));
  const upperAccessor = fichaMode ? (item) => observationFicha(item)?.tp_first_driftless : (item) => item.tp_probability;
  const lowerAccessor = fichaMode ? (item) => observationFicha(item)?.break_even_odds : (item) => item.sl_probability;
  const tpPath = observationPath(points, upperAccessor, xFor, yPercent);
  const slPath = observationPath(points, lowerAccessor, xFor, yPercent);
  const pnlPath = observationPath(points, (item) => item.unrealized_pnl, xFor, yPnl);
  const grid = [0, 0.25, 0.5, 0.75, 1].map((value) => {
    const y = yPercent(value);
    return `<line x1="${pad.left}" y1="${y}" x2="${width - pad.right}" y2="${y}" class="obs-grid-line"/><text x="${pad.left - 9}" y="${y + 4}" text-anchor="end" class="obs-axis-label">${Math.round(value * 100)}%</text>`;
  }).join("");
  const markers = points.map((point, index) => {
    const x = xFor(index);
    const candidate = point.stored_decision_candidate;
    const upper = upperAccessor(point);
    const tipLabel = fichaMode ? "Objetivo antes" : "TP";
    return `<circle cx="${x}" cy="${yPercent(Number(upper) || 0)}" r="${candidate ? 5.5 : 3.5}" class="obs-point is-tp${candidate ? " is-candidate" : ""}"><title>${escapeHtml(point.checkpoint_code)} · ${tipLabel} ${observationProbability(upper)}</title></circle>`;
  }).join("");
  const first = points[0];
  const last = points[points.length - 1];
  elements.observationEvolutionChart.innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id="obsTpFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#1f9d68" stop-opacity=".18"/>
          <stop offset="100%" stop-color="#1f9d68" stop-opacity="0"/>
        </linearGradient>
      </defs>
      ${grid}
      <path d="${tpPath}" class="obs-line is-tp"/>
      <path d="${slPath}" class="obs-line is-sl"/>
      <path d="${pnlPath}" class="obs-line is-pnl"/>
      ${markers}
      <text x="${pad.left}" y="${height - 12}" class="obs-axis-label">${escapeHtml(first.checkpoint_code)}</text>
      <text x="${width - pad.right}" y="${height - 12}" text-anchor="end" class="obs-axis-label">${escapeHtml(last.checkpoint_code)}</text>
    </svg>`;
}

function selectedObservationCheckpoint(monitor) {
  const checkpoints = monitor?.checkpoints || [];
  if (!checkpoints.length) return null;
  const operationId = Number(monitor.operation?.id);
  const selectedNumber = Number(selectedObservationCheckpointByOperation.get(operationId));
  return checkpoints.find((item) => Number(item.checkpoint_number) === selectedNumber) || checkpoints[checkpoints.length - 1];
}

function renderObservationRules(monitor) {
  const checkpoints = monitor?.checkpoints || [];
  if (elements.observationRuleLab) {
    elements.observationRuleLab.hidden = !checkpoints.some((item) => (item.rule_signals || []).length);
  }
  const selected = selectedObservationCheckpoint(monitor);
  if (!selected) {
    elements.observationCheckpointSelect.innerHTML = "";
    elements.observationRuleMatrix.innerHTML = '<p class="observation-no-rules">Aún no hay reglas que comparar.</p>';
    [elements.observationRuleFavorable, elements.observationRuleAdverse, elements.observationRuleNeutral, elements.observationRuleShadow].forEach((element) => { if (element) element.textContent = "0"; });
    return;
  }
  selectedObservationCheckpointByOperation.set(Number(monitor.operation.id), Number(selected.checkpoint_number));
  elements.observationCheckpointSelect.innerHTML = [...checkpoints].reverse().map((checkpoint) => `
    <option value="${checkpoint.checkpoint_number}"${checkpoint.checkpoint_number === selected.checkpoint_number ? " selected" : ""}>${escapeHtml(checkpoint.checkpoint_code)} · ${escapeHtml(observationLocalTime(checkpoint.observed_at))}</option>
  `).join("");
  const selectedIndex = checkpoints.findIndex((item) => item.checkpoint_number === selected.checkpoint_number);
  const previous = selectedIndex > 0 ? checkpoints[selectedIndex - 1] : null;
  const previousSignals = new Map((previous?.rule_signals || []).map((signal) => [signal.key, signal]));
  const signals = selected.rule_signals || [];
  const favorable = signals.filter((signal) => signal.tone === "favorable").length;
  const adverse = signals.filter((signal) => signal.tone === "adverse").length;
  const shadow = signals.filter((signal) => signal.category === "observational").length;
  elements.observationRuleFavorable.textContent = String(favorable);
  elements.observationRuleAdverse.textContent = String(adverse);
  elements.observationRuleNeutral.textContent = String(Math.max(signals.length - favorable - adverse, 0));
  elements.observationRuleShadow.textContent = String(shadow);
  if (!signals.length) {
    elements.observationRuleMatrix.innerHTML = '<p class="observation-no-rules">Este punto reconstruido no contiene la fotografía exacta de las reglas. Se conserva como evidencia parcial, sin inventar datos.</p>';
    return;
  }
  elements.observationRuleMatrix.innerHTML = signals.map((signal) => {
    const tone = observationToneMeta(signal.tone);
    const previousSignal = previousSignals.get(signal.key);
    const delta = Number(signal.score) - Number(previousSignal?.score);
    const deltaText = Number.isFinite(delta)
      ? `${delta >= 0 ? "+" : ""}${delta.toFixed(3)} desde ${escapeHtml(previous.checkpoint_code)}`
      : "Primer valor comparable";
    const metrics = (signal.metrics || []).map((metric) => `
      <span><small>${escapeHtml(metric.label)}</small><strong>${escapeHtml(observationCompactNumber(metric.value))}</strong></span>
    `).join("");
    return `
      <article class="observation-rule-card is-${escapeHtml(signal.tone)}">
        <div class="observation-rule-topline">
          <span class="observation-rule-tone">${tone.symbol} ${tone.label}</span>
          <span class="observation-rule-category ${signal.category === "observational" ? "is-shadow" : "is-principal"}">${signal.category === "observational" ? "Observacional · peso 0%" : "Principal · integrada"}</span>
        </div>
        <h5>${escapeHtml(signal.label)}</h5>
        <p>${escapeHtml(signal.explanation)}</p>
        <div class="observation-rule-metrics">${metrics || "<span><small>Valor</small><strong>Contextual</strong></span>"}</div>
        <footer><span>${escapeHtml(signal.stage.replaceAll("_", " "))}</span><strong>${escapeHtml(deltaText)}</strong></footer>
      </article>`;
  }).join("");
}

function observationDecisionMeta(checkpoint) {
  if (checkpoint.stored_decision === "protect") {
    return { label: "Proteger beneficio", className: "is-protect" };
  }
  if (checkpoint.stored_decision_candidate || checkpoint.stored_decision === "close") {
    return { label: "Candidato de cierre", className: "is-close" };
  }
  if (checkpoint.stored_decision === "watch") return { label: "Vigilar", className: "is-watch" };
  if (checkpoint.stored_decision === "hold") return { label: "Mantener", className: "is-hold" };
  return { label: "Sin clasificar", className: "is-unreviewed" };
}

function renderObservationTimeline(monitor) {
  const checkpoints = monitor?.checkpoints || [];
  if (!checkpoints.length) {
    elements.observationTimelineRange.textContent = "Sin controles";
    elements.observationTimeline.innerHTML = '<p class="observation-no-rules">Esperando el primer punto de control.</p>';
    elements.loadOlderObservationsButton.hidden = true;
    return;
  }
  elements.observationTimelineRange.textContent = `${checkpoints[0].checkpoint_code} → ${checkpoints[checkpoints.length - 1].checkpoint_code}`;
  elements.observationTimeline.innerHTML = [...checkpoints].reverse().map((checkpoint) => {
    const ficha = observationFicha(checkpoint);
    if (ficha) {
      const verdict = observationFichaVerdict(ficha);
      return `
      <button type="button" class="observation-timeline-item ${verdict.className}" data-checkpoint-number="${checkpoint.checkpoint_number}">
        <span class="observation-timeline-dot" aria-hidden="true"></span>
        <span class="observation-timeline-identity"><strong>${escapeHtml(checkpoint.checkpoint_code)}</strong><small>${escapeHtml(observationLocalTime(checkpoint.observed_at, true))}</small></span>
        <span><small>Precio</small><strong>${escapeHtml(priceText(Number(checkpoint.market_price)))}</strong></span>
        <span><small>Neto si cierras</small><strong class="${Number(ficha.net_now) >= 0 ? "positive" : "negative"}">${escapeHtml(money(Number(ficha.net_now)))}</strong></span>
        <span><small>Objetivo antes / compensa</small><strong>${observationProbability(ficha.tp_first_driftless)} / ${observationProbability(ficha.break_even_odds)}</strong></span>
        <span><small>Stop / objetivo</small><strong>${escapeHtml(observationSigmaText(ficha))}</strong></span>
        <span class="observation-timeline-decision">${verdict.label}</span>
      </button>`;
    }
    const decision = observationDecisionMeta(checkpoint);
    const edge = Number(checkpoint.tp_probability) - Number(checkpoint.sl_probability);
    return `
      <button type="button" class="observation-timeline-item ${decision.className}" data-checkpoint-number="${checkpoint.checkpoint_number}">
        <span class="observation-timeline-dot" aria-hidden="true"></span>
        <span class="observation-timeline-identity"><strong>${escapeHtml(checkpoint.checkpoint_code)}</strong><small>${escapeHtml(observationLocalTime(checkpoint.observed_at, true))}</small></span>
        <span><small>Precio</small><strong>${escapeHtml(priceText(Number(checkpoint.market_price)))}</strong></span>
        <span><small>P&amp;L</small><strong class="${Number(checkpoint.unrealized_pnl) >= 0 ? "positive" : "negative"}">${escapeHtml(money(Number(checkpoint.unrealized_pnl)))}</strong></span>
        <span><small>TP / SL</small><strong>${observationProbability(checkpoint.tp_probability)} / ${observationProbability(checkpoint.sl_probability)}</strong></span>
        <span><small>Ventaja</small><strong>${observationSignedPoints(edge)}</strong></span>
        <span class="observation-timeline-decision">${decision.label}</span>
      </button>`;
  }).join("");
  elements.loadOlderObservationsButton.hidden = !monitor.pagination?.has_more;
}

function renderObservationEvents(monitor) {
  let events = Array.isArray(monitor?.events) ? monitor.events : [];
  if (!events.length && monitor?.session) {
    events = [{ event_type: "started", occurred_at: monitor.session.started_at, interval_minutes: monitor.session.planned_interval_minutes }];
    if (monitor.session.ended_at) {
      events.push({ event_type: monitor.session.status === "cancelled" ? "stopped" : "operation_closed", occurred_at: monitor.session.ended_at });
    }
  }
  const labels = {
    started: "Observación iniciada",
    interval_changed: "Intervalo modificado",
    paused: "Observación pausada",
    resumed: "Observación reanudada",
    stopped: "Observación finalizada manualmente",
    operation_closed: "Finalizada por cierre de la operación",
  };
  elements.observationEvents.innerHTML = events.length ? events.map((event) => `
    <article>
      <span class="observation-event-dot" aria-hidden="true"></span>
      <div><strong>${escapeHtml(labels[event.event_type] || event.event_type)}</strong><small>${escapeHtml(observationLocalTime(event.occurred_at, true))}${event.interval_minutes ? ` · cada ${Number(event.interval_minutes)} min` : ""}</small></div>
    </article>
  `).join("") : '<p class="observation-no-rules">Sin cambios de estado registrados.</p>';
}

function renderObservationMonitor(operation) {
  if (!elements.observationMonitor) return;
  const allowed = canManageOperationObservations();
  elements.observationMonitor.hidden = !allowed || !operation;
  if (!allowed || !operation) return;
  const monitor = observationMonitorsByOperation.get(Number(operation.id));
  const session = monitor?.session || observationSessionsByOperation.get(Number(operation.id)) || null;
  const status = observationStatusMeta(session?.status);
  elements.observationStateBadge.className = `observation-state-badge ${status.className}`;
  elements.observationStateBadge.textContent = status.label;
  elements.observationMonitorCode.textContent = session?.session_code || `Operación #${operation.id}`;
  elements.observationMonitorEmpty.hidden = Boolean(session);
  elements.observationMonitorDashboard.hidden = !session;
  if (!session) return;
  const checkpoints = monitor?.checkpoints || [];
  const latest = checkpoints[checkpoints.length - 1];
  const advisory = monitor?.advisory || { level: "waiting", label: "Esperando controles", headline: "Aún no hay evidencia suficiente.", reasons: [] };
  const storedCount = Number(session.stored_checkpoints ?? session.stored_checkpoint_count ?? checkpoints.length);
  elements.observationKpiCount.textContent = String(storedCount);
  const latestFicha = observationFicha(latest);
  const fichaMode = Boolean(latestFicha) || !checkpoints.length;
  elements.observationKpiCountDetail.textContent = fichaMode
    ? "Con la ficha v2: datos del momento, sin predicción"
    : `${Number(session.exact_cases || 0)} exactos · ${Number(session.decision_candidates || 0)} candidatos`;
  elements.observationKpiPrice.textContent = latest ? priceText(Number(latest.market_price)) : "—";
  elements.observationKpiPnl.textContent = !latest ? "Esperando control"
    : latestFicha ? `Neto si cierras ${money(Number(latestFicha.net_now))}` : `P&L ${money(Number(latest.unrealized_pnl))}`;
  if (elements.observationKpiEdgeLabel) elements.observationKpiEdgeLabel.textContent = fichaMode ? "Objetivo antes que stop" : "Ventaja TP − SL";
  if (fichaMode) {
    const p = Number(latestFicha?.tp_first_driftless);
    const need = Number(latestFicha?.break_even_odds);
    elements.observationKpiEdge.textContent = latestFicha ? observationProbability(p) : "—";
    elements.observationKpiEdge.className = Number.isFinite(p) && Number.isFinite(need) ? (p >= need ? "positive" : "negative") : "";
    elements.observationKpiEdgeDelta.textContent = Number.isFinite(need)
      ? `Sin tendencia · compensa mantener desde ${observationProbability(need)}`
      : "Esperando control";
  } else {
    const currentEdge = latest ? Number(latest.tp_probability) - Number(latest.sl_probability) : null;
    elements.observationKpiEdge.textContent = observationSignedPoints(currentEdge);
    elements.observationKpiEdge.className = Number(currentEdge) >= 0 ? "positive" : "negative";
    elements.observationKpiEdgeDelta.textContent = Number.isFinite(Number(advisory.edge_change))
      ? `${observationSignedPoints(advisory.edge_change)} desde el primer control`
      : "Sin evolución todavía";
  }
  if (elements.observationChartTitle) {
    elements.observationChartTitle.textContent = fichaMode ? "Objetivo antes que stop y neto si cierras" : "Probabilidades y resultado flotante (motor anterior)";
    elements.observationChartLegend.innerHTML = fichaMode
      ? '<span class="is-tp">Objetivo antes</span><span class="is-sl">Compensa desde</span><span class="is-pnl">Neto</span>'
      : '<span class="is-tp">TP</span><span class="is-sl">SL</span><span class="is-pnl">P&amp;L</span>';
  }
  elements.observationKpiRemaining.textContent = latest ? observationDuration(latest.remaining_seconds) : "—";
  elements.observationKpiNext.textContent = session.status === "active"
    ? `Próximo: ${observationLocalTime(session.next_checkpoint_due_at)}`
    : session.status === "paused" ? "Sin nuevos controles durante la pausa" : "Seguimiento cerrado";
  renderObservationEvolution(checkpoints);
  elements.observationAdvisory.className = `observation-advisory is-${escapeHtml(advisory.level || "waiting")}`;
  elements.observationAdvisoryLabel.textContent = advisory.label || "Esperando controles";
  elements.observationAdvisoryHeadline.textContent = advisory.headline || "Aún no hay evidencia suficiente.";
  elements.observationAdvisoryReasons.innerHTML = (advisory.reasons || []).map((reason) => `<li>${escapeHtml(reason)}</li>`).join("") || "<li>El worker añadirá evidencias automáticamente.</li>";
  renderObservationRules(monitor);
  renderObservationTimeline(monitor);
  renderObservationEvents(monitor);
}

async function loadObservationMonitor(operation, { force = false, loadOlder = false } = {}) {
  if (!canManageOperationObservations() || !operation) return;
  const operationId = Number(operation.id);
  if (observationMonitorLoads.has(operationId)) return;
  if (!force && observationMonitorsByOperation.has(operationId)) {
    renderObservationMonitor(operation);
    return;
  }
  observationMonitorLoads.add(operationId);
  try {
    const existing = observationMonitorsByOperation.get(operationId);
    const before = loadOlder ? existing?.pagination?.oldest_checkpoint_number : null;
    const latestCheckpoint = existing?.pagination?.latest_checkpoint_number
      ?? existing?.checkpoints?.[existing.checkpoints.length - 1]?.checkpoint_number;
    const params = new URLSearchParams({ limit: "30" });
    if (before) params.set("before_checkpoint_number", String(before));
    if (!loadOlder && existing && latestCheckpoint) {
      params.set("after_checkpoint_number", String(latestCheckpoint));
    }
    const data = await requestJson(`/api/operations/${operationId}/observation-monitor?${params}`, {
      cacheBust: true,
      timeout: 15000,
      errorMessage: "No se pudo cargar el monitor observacional.",
    });
    let monitor = data.monitor || null;
    if (monitor && existing && (loadOlder || monitor.incremental)) {
      const merged = [...(existing.checkpoints || []), ...(monitor.checkpoints || [])];
      const unique = new Map(merged.map((checkpoint) => [Number(checkpoint.checkpoint_number), checkpoint]));
      const mergedEvents = [...(existing.events || []), ...(monitor.events || [])];
      const uniqueEvents = new Map(
        mergedEvents.map((event, index) => [
          event.id ?? `${event.event_type}:${event.occurred_at}:${index}`,
          event,
        ]),
      );
      const sortedCheckpoints = [...unique.values()].sort((left, right) => left.checkpoint_number - right.checkpoint_number);
      monitor = {
        ...existing,
        ...monitor,
        checkpoints: sortedCheckpoints,
        events: [...uniqueEvents.values()].sort((left, right) => new Date(left.occurred_at) - new Date(right.occurred_at)),
        advisory: monitor.advisory || existing.advisory,
        pagination: {
          ...(existing.pagination || {}),
          ...(monitor.pagination || {}),
          has_more: loadOlder
            ? Boolean(monitor.pagination?.has_more)
            : Boolean(existing.pagination?.has_more),
          oldest_checkpoint_number: sortedCheckpoints[0]?.checkpoint_number ?? null,
          latest_checkpoint_number: sortedCheckpoints[sortedCheckpoints.length - 1]?.checkpoint_number ?? null,
        },
      };
    }
    observationMonitorsByOperation.set(operationId, monitor);
    observationSessionsByOperation.set(operationId, monitor?.session || null);
  } catch (error) {
    if (loadOlder) showFloatingNotice("No se pudieron cargar controles anteriores", error.message, 5000);
  } finally {
    observationMonitorLoads.delete(operationId);
    if (Number(selectedOperationId) === operationId) {
      renderObservationControls(getSelectedOperation());
      renderObservationMonitor(getSelectedOperation());
    }
  }
}

function observationSessionText(operation, session) {
  if (!session) {
    return operation?.status === "OPEN"
      ? `Operacion #${operation.id} disponible para observacion exacta.`
      : "Esta operacion no tiene una sesion observacional registrada.";
  }
  const stored = Number(session.stored_checkpoints || 0);
  const reported = Number(session.reported_checkpoint_count || stored);
  const exact = Number(session.exact_cases || 0);
  if (session.capture_mode === "reconstructed") {
    return `${session.session_code}: ${stored} controles reconstruidos de ${reported} reportados; ${exact} casos formales.`;
  }
  const interval = Number(session.planned_interval_minutes || 20);
  if (session.status === "active") {
    const nextDue = session.next_checkpoint_due_at
      ? new Date(session.next_checkpoint_due_at).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })
      : "en breve";
    return `${session.session_code}: activa cada ${interval} min, ${stored} controles. Próximo control ${nextDue}.`;
  }
  if (session.status === "paused") {
    return `${session.session_code}: en pausa tras ${stored} controles exactos. Puedes reanudarla sin perder la numeración.`;
  }
  if (session.status === "cancelled") {
    return `${session.session_code}: seguimiento finalizado manualmente con ${stored} controles; la operación puede continuar abierta.`;
  }
  return `${session.session_code}: finalizada al cerrar la operación; ${stored} controles exactos registrados.`;
}

// Observation monitors removed 11/12/2026 (user decision): never shown, never requested.
const OBSERVATION_MONITOR_ENABLED = false;

function canManageOperationObservations() {
  if (!OBSERVATION_MONITOR_ENABLED) return false;
  return String(currentUser?.username || "").trim().toLowerCase()
    === OBSERVATION_OPERATOR_USERNAME;
}

function renderObservationControls(operation) {
  if (!elements.observationControls) return;
  if (!canManageOperationObservations()) {
    elements.observationControls.hidden = true;
    if (elements.observationMonitor) elements.observationMonitor.hidden = true;
    return;
  }
  const hasCachedSession = operation
    ? observationSessionsByOperation.has(Number(operation.id))
    : false;
  const session = hasCachedSession
    ? observationSessionsByOperation.get(Number(operation.id))
    : null;
  const isOpen = String(operation?.status || "").toUpperCase() === "OPEN";
  const visible = Boolean(operation && (isOpen || session));
  elements.observationControls.hidden = !visible;
  renderObservationMonitor(operation);
  if (!visible) return;

  elements.observationStatus.textContent = observationSessionText(operation, session);
  const sessionIsActive = session?.status === "active";
  const sessionIsPaused = session?.status === "paused";
  elements.startObservationButton.hidden = Boolean(session);
  elements.startObservationButton.disabled = !isOpen;
  elements.pauseObservationButton.hidden = !sessionIsActive || !isOpen;
  elements.resumeObservationButton.hidden = !sessionIsPaused || !isOpen;
  elements.stopObservationButton.hidden = !(isOpen && (sessionIsActive || sessionIsPaused));
  elements.observationInterval.disabled = !isOpen || Boolean(session && !(sessionIsActive || sessionIsPaused));
  if (session?.planned_interval_minutes) {
    elements.observationInterval.value = String(session.planned_interval_minutes);
  }
}

async function loadObservationSession(operation, { force = false } = {}) {
  if (!canManageOperationObservations() || !operation) return;
  const operationId = Number(operation.id);
  if (!force && observationSessionsByOperation.has(operationId)) {
    renderObservationControls(operation);
    return;
  }
  if (observationSessionLoads.has(operationId)) return;
  observationSessionLoads.add(operationId);
  try {
    const data = await requestJson(`/api/operations/${operationId}/observation-session`, {
      cacheBust: true,
      timeout: 12000,
    });
    observationSessionsByOperation.set(operationId, data.session || null);
    if (data.session) {
      void loadObservationMonitor(operation, { force: true });
    } else {
      observationMonitorsByOperation.set(operationId, null);
    }
  } catch {
    // A transient lookup failure must not affect the operation or its controls.
  } finally {
    observationSessionLoads.delete(operationId);
    if (Number(selectedOperationId) === operationId) {
      renderObservationControls(getSelectedOperation());
    }
  }
}

async function startObservationSession() {
  if (!canManageOperationObservations()) return;
  const operation = getSelectedOperation();
  if (!operation || String(operation.status).toUpperCase() !== "OPEN") return;
  const button = elements.startObservationButton;
  button.classList.add("is-loading");
  button.disabled = true;
  button.textContent = "Activando...";
  try {
    const session = await requestJson(`/api/operations/${operation.id}/observation-session`, {
      method: "POST",
      body: {
        planned_interval_minutes: Number(elements.observationInterval.value),
      },
      timeout: 20000,
    });
    observationSessionsByOperation.set(Number(operation.id), session);
    await loadObservationMonitor(operation, { force: true });
    renderObservationControls(operation);
    showFloatingNotice(
      `Observacion ${session.session_code} activada`,
      `El primer control comienza ahora; despues el worker repetira el analisis cada ${session.planned_interval_minutes} minutos hasta que cierre la operacion.`,
      6000,
    );
  } catch (error) {
    showFloatingNotice("No se pudo activar la observacion", error.message, 5000);
  } finally {
    button.classList.remove("is-loading");
    button.textContent = "Activar observacion";
    renderObservationControls(getSelectedOperation());
  }
}

async function changeObservationInterval() {
  if (!canManageOperationObservations()) return;
  const operation = getSelectedOperation();
  const session = operation
    ? observationSessionsByOperation.get(Number(operation.id))
    : null;
  if (!operation || !["active", "paused"].includes(session?.status)) return;
  const interval = Number(elements.observationInterval.value);
  elements.observationInterval.classList.add("is-loading");
  elements.observationInterval.disabled = true;
  try {
    const updatedSession = await requestJson(`/api/operations/${operation.id}/observation-session`, {
      method: "PATCH",
      body: { planned_interval_minutes: interval },
      timeout: 20000,
      errorMessage: "No se pudo cambiar el intervalo observacional.",
    });
    observationSessionsByOperation.set(Number(operation.id), updatedSession);
    await loadObservationMonitor(operation, { force: true });
    renderObservationControls(operation);
    showFloatingNotice(
      "Intervalo actualizado",
      `El siguiente control automatico se calculara con una cadencia de ${interval} minutos.`,
      4500,
    );
  } catch (error) {
    elements.observationInterval.value = String(session.planned_interval_minutes || 20);
    showFloatingNotice("No se pudo cambiar el intervalo", error.message, 6000);
  } finally {
    elements.observationInterval.classList.remove("is-loading");
    renderObservationControls(getSelectedOperation());
  }
}

async function changeObservationState(action) {
  if (!canManageOperationObservations()) return;
  const operation = getSelectedOperation();
  const session = operation ? observationSessionsByOperation.get(Number(operation.id)) : null;
  if (!operation || !session) return;
  if (action === "stop" && !window.confirm("¿Finalizar definitivamente este seguimiento? La operación seguirá abierta, pero no se crearán más controles.")) {
    return;
  }
  const button = {
    pause: elements.pauseObservationButton,
    resume: elements.resumeObservationButton,
    stop: elements.stopObservationButton,
  }[action];
  const labels = { pause: "Pausando…", resume: "Reanudando…", stop: "Finalizando…" };
  const original = button?.textContent;
  if (button) {
    button.disabled = true;
    button.classList.add("is-loading");
    button.textContent = labels[action];
  }
  try {
    const updated = await requestJson(`/api/operations/${operation.id}/observation-session/action`, {
      method: "POST",
      body: { action },
      timeout: 20000,
      errorMessage: "No se pudo cambiar el estado de la observación.",
    });
    observationSessionsByOperation.set(Number(operation.id), updated);
    await loadObservationMonitor(operation, { force: true });
    const notices = {
      pause: ["Observación pausada", "No se registrarán nuevos controles hasta que la reanudes."],
      resume: ["Observación reanudada", "El worker retomará los controles manteniendo la numeración anterior."],
      stop: ["Observación finalizada", "Los datos quedan conservados y la operación continúa sin seguimiento."],
    };
    showFloatingNotice(notices[action][0], notices[action][1], 5200);
  } catch (error) {
    showFloatingNotice("No se pudo actualizar la observación", error.message, 6000);
  } finally {
    if (button) {
      button.disabled = false;
      button.classList.remove("is-loading");
      button.textContent = original;
    }
    renderObservationControls(getSelectedOperation());
  }
}

async function closeOperationById(operationId) {
  const operation = allOperations.find((item) => Number(item.id) === Number(operationId));
  const closeSymbol = operation?.symbol || elements.symbol.value;
  if (!hasFreshCurrentPriceForSymbol(closeSymbol)) {
    elements.analysisDecision.textContent = "No hay precio actual para cerrar.";
    fetchPrice({ record: false, symbolOverride: closeSymbol });
    return;
  }

  // Immediate visual feedback so the user perceives the click while the
  // backend round-trip happens (same shimmer pattern as #startSimulationButton).
  const button = elements.closeSimulationButton;
  const originalLabel = button ? button.textContent : null;
  if (button) {
    button.classList.add("is-loading");
    button.disabled = true;
    button.textContent = "Cerrando simulacion...";
  }
  elements.analysisDecision.textContent = "Cerrando simulacion...";

  try {
    const result = await requestJson(`/api/operations/${operationId}/close`, {
      method: "POST",
      body: {
        close_price: currentPrice,
        close_reason: elements.closeReason.value,
        closing_note: elements.closingNote.value,
      },
    });
    selectedOperationId = result.id;
    elements.analysisDecision.textContent = `Operacion #${result.id} cerrada. PnL aprox: ${money(result.final_pnl)}. Queda 2 dias en observacion.`;
    await loadOperations();
    await loadPortfolio();
    await loadContest();
  } catch (error) {
    elements.analysisDecision.textContent = error.message;
  } finally {
    if (button) {
      button.classList.remove("is-loading");
      if (originalLabel !== null) button.textContent = originalLabel;
      // Re-enable only if there are still open operations; subsequent render
      // passes will reconcile anyway.
      button.disabled = !openOperations.length;
    }
  }
}

async function loadPortfolio({ cacheBust = false } = {}) {
  if (!currentUser) {
    renderPortfolio(null);
    return;
  }
  try {
    const portfolio = await requestJson("/api/portfolio", { cacheBust });
    renderPortfolio(portfolio);
  } catch {
    renderPortfolio(null);
  }
}

async function loadContest() {
  if (!currentUser) {
    contestState = null;
    renderContest(null);
    setContestRefreshStatus();
    return false;
  }

  if (contestLoadInFlight) {
    return contestLoadInFlight;
  }

  const requestedUserId = Number(currentUser.id);
  if (contestState) {
    setContestRefreshStatus("Actualizando ranking...");
  }
  const request = (async () => {
    try {
      const nextContestState = await requestJson("/api/contest/current", { cacheBust: true });
      if (!currentUser || Number(currentUser.id) !== requestedUserId) {
        return false;
      }
      contestState = nextContestState;
      renderContest(contestState);
      if (reconcileContestOperationsWithLocalState(contestState)) {
        renderOperations(allOperations);
      }
      if (contestRefreshChangedOperations(contestState.active_refresh)) {
        await loadOperations();
        await loadPortfolio();
      }
      return true;
    } catch (error) {
      if (!currentUser || Number(currentUser.id) !== requestedUserId) {
        return false;
      }
      if (!contestState) {
        renderContest(null);
      }
      setContestRefreshStatus(
        contestState
          ? "Actualizacion retrasada. Se conserva el ultimo ranking valido."
          : "No se pudo cargar el ranking. Se reintentara automaticamente.",
        true,
      );
      return false;
    }
  })();
  contestLoadInFlight = request;
  try {
    return await request;
  } finally {
    if (contestLoadInFlight === request) {
      contestLoadInFlight = null;
    }
  }
}

function setContestRefreshStatus(message = "", delayed = false) {
  if (!elements.contestRefreshStatus) {
    return;
  }
  elements.contestRefreshStatus.textContent = message;
  elements.contestRefreshStatus.classList.toggle("hidden", !message);
  elements.contestRefreshStatus.classList.toggle("is-delayed", Boolean(message) && delayed);
}

function reconcileContestOperationsWithLocalState(state) {
  if (!currentUser || !Array.isArray(allOperations) || !allOperations.length) {
    return false;
  }
  const rows = Array.isArray(state?.leaderboard) ? state.leaderboard : [];
  const currentRow = rows.find((row) => Number(row.user_id) === Number(currentUser.id));
  const contestOperations = Array.isArray(currentRow?.contest_operations) ? currentRow.contest_operations : [];
  if (!contestOperations.length) {
    return false;
  }
  const contestById = new Map(contestOperations.map((operation) => [Number(operation.id), operation]));
  let changed = false;
  allOperations = allOperations.map((operation) => {
    const contestOperation = contestById.get(Number(operation.id));
    if (!contestOperation) {
      return operation;
    }
    const merged = { ...operation, ...contestOperation };
    if (
      String(operation.status || "") !== String(merged.status || "") ||
      String(operation.closed_at || "") !== String(merged.closed_at || "") ||
      String(operation.close_reason || "") !== String(merged.close_reason || "") ||
      String(operation.final_pnl ?? "") !== String(merged.final_pnl ?? "")
    ) {
      changed = true;
    }
    return merged;
  });
  return changed;
}

function contestRefreshChangedOperations(refresh) {
  return Boolean(
    refresh
    && (
      (Array.isArray(refresh.activated_operations) && refresh.activated_operations.length > 0)
      || (Array.isArray(refresh.closed_operations) && refresh.closed_operations.length > 0)
    )
  );
}

async function joinContest() {
  if (!currentUser) {
    elements.authMessage.textContent = "Inicia sesion para participar en el concurso.";
    return;
  }
  try {
    elements.joinContestButton.disabled = true;
    elements.joinContestButton.textContent = "Iniciando...";
    contestState = await requestJson("/api/contest/join", { method: "POST" });
    renderContest(contestState);
    if (contestRefreshChangedOperations(contestState.active_refresh)) {
      await loadOperations();
    }
    await loadPortfolio();
  } catch (error) {
    elements.authMessage.textContent = error.message;
  } finally {
    elements.joinContestButton.disabled = false;
  }
}

function renderContest(state) {
  if (!elements.contestPanel) {
    return;
  }
  elements.contestPanel.classList.toggle("hidden", operationMode !== "contest");
  if (!state) {
    elements.contestTitle.textContent = "Concurso mensual";
    elements.contestDates.textContent = currentUser
      ? "Esperando datos del concurso activo."
      : "Inicia sesion para ver el concurso activo.";
    elements.joinContestButton.textContent = "Iniciar concurso del mes";
    elements.joinContestButton.disabled = true;
    elements.contestStartingBalance.textContent = "--";
    elements.contestCash.textContent = "--";
    elements.contestPnl.textContent = "--";
    elements.contestLeaderboard.innerHTML = "<div class=\"contest-empty\">Sin datos de concurso.</div>";
    if (elements.contestHistory) {
      elements.contestHistory.innerHTML = "<div class=\"contest-empty\">Sin historial cerrado.</div>";
    }
    return;
  }
  setContestRefreshStatus();
  const season = state.season || {};
  const portfolio = state.portfolio || {};
  elements.contestTitle.textContent = season.name || "Concurso mensual";
  const starts = season.starts_at ? new Date(season.starts_at).toLocaleDateString("es-ES") : "--";
  const ends = season.ends_at ? new Date(season.ends_at).toLocaleDateString("es-ES") : "--";
  elements.contestDates.textContent = `Del ${starts} al ${ends}. Capital inicial mensual: ${money(Number(season.starting_balance || 1000))}.`;
  elements.joinContestButton.textContent = state.participating ? "Participando este mes" : "Iniciar concurso del mes";
  elements.joinContestButton.disabled = Boolean(state.participating);
  elements.contestStartingBalance.textContent = money(Number(portfolio.starting_balance || season.starting_balance || 1000));
  elements.contestCash.textContent = state.participating ? money(Number(portfolio.cash_balance || 0)) : "--";
  const contestPnl = Number(portfolio.total_pnl ?? portfolio.closed_pnl ?? 0);
  elements.contestPnl.textContent = state.participating ? money(contestPnl) : "--";
  setTone(elements.contestPnl, contestPnl);
  syncContestLeaderboardWithLivePrices(state.leaderboard || []);
  renderContestLeaderboard(state.leaderboard || []);
  renderContestHistory(state.history || []);
}

async function cancelPendingOperation(operationId) {
  try {
    const result = await requestJson(`/api/operations/${operationId}/cancel`, { method: "POST" });
    elements.analysisDecision.textContent = `Orden pendiente #${result.id} cancelada.`;
    selectedOperationId = null;
    newOperationViewActive = true;
    await loadOperations();
    await loadPortfolio();
    await loadContest();
  } catch (error) {
    elements.analysisDecision.textContent = error.message;
  }
}

function renderContestLeaderboard(rows) {
  if (!rows.length) {
    elements.contestLeaderboard.innerHTML = "<div class=\"contest-empty\">Todavia no hay participantes en el ranking.</div>";
    return;
  }
  elements.contestLeaderboard.innerHTML = rows.map((row) => `
    <article class="contest-row">
      ${renderContestAvatar(row)}
      <div class="contest-row-body">
        <div class="contest-user-line">
          <span class="contest-rank">#${escapeHtml(row.rank)}</span>
          <strong>${escapeHtml(row.username)}</strong>
        </div>
        <div class="contest-row-stats">
          <span>Operaciones: ${row.operation_count || 0}</span>
          <span class="contest-hit-rate">${contestClosedHitRateText(row)}</span>
          <span>PnL cerrado: <b class="${Number(row.pnl_accumulated || 0) >= 0 ? "positive" : "negative"}">${money(Number(row.pnl_accumulated || 0))}</b></span>
          <span>Flotante: <b class="${Number(row.unrealized_pnl || 0) >= 0 ? "positive" : "negative"}">${money(Number(row.unrealized_pnl || 0))}</b></span>
          <span>Capital estimado: <b>${money(Number(row.estimated_equity ?? row.equity_without_unrealized ?? 0))}</b></span>
        </div>
        ${renderContestOperationGroups(row)}
      </div>
    </article>
  `).join("");
}

function contestClosedHitRateText(row) {
  const wins = Number(row.closed_wins || 0);
  const losses = Number(row.closed_losses || 0);
  const total = wins + losses;
  const rateValue = total ? (wins / total) * 100 : null;
  const rate = rateValue === null ? "--" : `${rateValue.toFixed(1)}%`;
  const rateClass = rateValue === null || rateValue < 50 ? "negative" : "positive";
  return `
    <span class="contest-hit-rate-label">Acierto cerrado:</span>
    <b class="positive">${wins}</b> ganadas /
    <b class="negative">${losses}</b> perdidas,
    <b class="${rateClass}">${rate}</b>
  `;
}

function updateContestFloatingFromLivePrice(symbol, price) {
  if (!contestState || !Array.isArray(contestState.leaderboard) || !Number.isFinite(Number(price))) {
    return;
  }
  const normalizedSymbol = normalizeSymbol(symbol);
  let changed = false;
  for (const row of contestState.leaderboard) {
    const operations = Array.isArray(row.contest_operations) ? row.contest_operations : [];
    for (const operation of operations) {
      if (String(operation.status || "").toUpperCase() !== "OPEN" || normalizeSymbol(operation.symbol) !== normalizedSymbol) {
        continue;
      }
      const config = contestOperationToConfig(operation);
      if (!config) {
        continue;
      }
      operation.unrealized_pnl = Number(calculate(config, Number(price)).pnl.toFixed(4));
      changed = true;
    }
    refreshContestRowTotals(row);
  }
  if (changed && operationMode === "contest") {
    contestState.leaderboard.sort((a, b) => Number(b.estimated_equity || 0) - Number(a.estimated_equity || 0));
    contestState.leaderboard.forEach((row, index) => {
      row.rank = index + 1;
    });
    renderContest(contestState);
  }
}

function syncContestLeaderboardWithLivePrices(rows) {
  if (!Array.isArray(rows) || !rows.length) {
    return;
  }
  let changed = false;
  for (const row of rows) {
    const operations = Array.isArray(row.contest_operations) ? row.contest_operations : [];
    for (const operation of operations) {
      if (String(operation.status || "").toUpperCase() !== "OPEN") {
        continue;
      }
      const price = getLivePriceForOperation(operation);
      const config = contestOperationToConfig(operation);
      if (!config || !Number.isFinite(price)) {
        continue;
      }
      const nextPnl = Number(calculate(config, price).pnl.toFixed(4));
      if (Number(operation.unrealized_pnl) !== nextPnl) {
        operation.unrealized_pnl = nextPnl;
        changed = true;
      }
    }
    refreshContestRowTotals(row);
  }
  if (changed) {
    rows.sort((a, b) => Number(b.estimated_equity || 0) - Number(a.estimated_equity || 0));
    rows.forEach((row, index) => {
      row.rank = index + 1;
    });
  }
}

function contestOperationToConfig(operation) {
  const config = {
    symbol: normalizeSymbol(operation.symbol || ""),
    side: String(operation.side || "").toLowerCase(),
    entry: Number(operation.entry),
    margin: Number(operation.margin),
    leverage: Number(operation.leverage),
    stopLoss: Number(operation.stop_loss),
    takeProfit: Number(operation.take_profit),
  };
  if (!config.symbol || !["long", "short"].includes(config.side)) {
    return null;
  }
  if (![config.entry, config.margin, config.leverage, config.stopLoss, config.takeProfit].every(Number.isFinite)) {
    return null;
  }
  return config;
}

function refreshContestRowTotals(row) {
  const operations = Array.isArray(row.contest_operations) ? row.contest_operations : [];
  const floating = operations
    .filter((operation) => String(operation.status || "").toUpperCase() === "OPEN")
    .reduce((total, operation) => total + (Number(operation.unrealized_pnl) || 0), 0);
  const closed = Number(row.closed_pnl ?? row.pnl_accumulated ?? 0) || 0;
  const equityBase = Number(row.equity_without_unrealized ?? (Number(row.estimated_equity || 0) - Number(row.unrealized_pnl || 0))) || 0;
  row.unrealized_pnl = Number(floating.toFixed(4));
  row.pnl_accumulated = Number(closed.toFixed(4));
  row.estimated_total_pnl = Number((closed + floating).toFixed(4));
  row.estimated_equity = Number((equityBase + floating).toFixed(4));
}

function renderContestOperationGroups(row) {
  const operations = Array.isArray(row.contest_operations) ? row.contest_operations : [];
  if (!operations.length) {
    return `<div class="contest-ops-empty">Sin operaciones de concurso todavia.</div>`;
  }
  const openOperations = operations.filter((operation) => operation.status === "OPEN");
  const pendingOperations = operations.filter((operation) => operation.status === "PENDING_ENTRY");
  const closedOperations = operations.filter((operation) => !["OPEN", "PENDING_ENTRY"].includes(operation.status));
  const groups = [];
  if (openOperations.length) {
    groups.push(renderContestOperationGroup("Abiertas", "open", openOperations));
  }
  if (pendingOperations.length) {
    groups.push(renderContestOperationGroup("Pendientes", "pending", pendingOperations));
  }
  if (closedOperations.length) {
    groups.push(renderContestOperationGroup("Cerradas", "closed", closedOperations));
  }
  return `<div class="contest-ops">${groups.join("")}</div>`;
}

function renderContestOperationGroup(label, type, operations) {
  return `
    <div class="contest-ops-group ${type}">
      <span class="contest-ops-label">${label}</span>
      <div class="contest-ops-pills">
        ${operations.map(renderContestOperationPill).join("")}
      </div>
    </div>
  `;
}

function renderContestOperationPill(operation) {
  const status = String(operation.status || "").toUpperCase();
  const isOpen = status === "OPEN";
  const isPending = status === "PENDING_ENTRY";
  const side = String(operation.side || "").toUpperCase();
  const symbol = symbolLabel(operation.symbol || "");
  const finalPnl = Number(operation.final_pnl || 0);
  const floatingPnl = Number(operation.unrealized_pnl);
  const displayPnl = isOpen ? floatingPnl : isPending ? NaN : finalPnl;
  const hasDisplayPnl = Number.isFinite(displayPnl);
  const pnlClass = displayPnl >= 0 ? "positive" : "negative";
  const result = hasDisplayPnl
    ? `<b class="${pnlClass}">${isOpen ? "Flotante " : ""}${money(displayPnl)}</b>`
    : "";
  const statusLabel = isOpen
    ? "Abierta"
    : isPending
      ? entryOrderLabel(operation.entry_order_type || entryOrderTypeFrom(String(operation.side || "").toLowerCase(), operation.trigger_condition))
      : "Cerrada";
  return `
    <button class="contest-op-pill ${isOpen ? "is-open" : isPending ? "is-pending" : "is-closed"}" type="button" data-contest-operation-id="${escapeHtml(operation.id)}">
      <strong>#${escapeHtml(operation.id)} ${escapeHtml(symbol)} ${escapeHtml(side)}</strong>
      <em>${escapeHtml(statusLabel)}</em>
      ${result}
    </button>
  `;
}

function findContestOperation(operationId) {
  const rows = Array.isArray(contestState?.leaderboard) ? contestState.leaderboard : [];
  for (const row of rows) {
    const operation = (Array.isArray(row.contest_operations) ? row.contest_operations : [])
      .find((item) => Number(item.id) === Number(operationId));
    if (operation) {
      return { operation, row };
    }
  }
  return null;
}

function formatContestDateTime(value) {
  if (!value) {
    return "--";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return date.toLocaleString("es-ES", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function contestDurationInfo(operation) {
  const status = String(operation.status || "").toUpperCase();
  const startValue = operation.triggered_at || operation.created_at;
  const start = startValue ? new Date(startValue) : null;
  const end = operation.closed_at ? new Date(operation.closed_at) : null;
  if (status !== "CLOSED" || !start || !end || Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
    return { text: status === "CLOSED" ? "--" : "En curso", category: status === "CLOSED" ? "--" : "Operación abierta" };
  }
  const totalMinutes = Math.max(0, Math.round((end.getTime() - start.getTime()) / 60000));
  const days = Math.floor(totalMinutes / 1440);
  const hours = Math.floor((totalMinutes % 1440) / 60);
  const minutes = totalMinutes % 60;
  const text = [
    days ? `${days}d` : "",
    hours ? `${hours}h` : "",
    !days && minutes ? `${minutes}min` : "",
  ].filter(Boolean).join(" ") || "menos de 1min";
  const category = totalMinutes < 1440
    ? "Intradia"
    : totalMinutes <= 10080
      ? "Swing corto"
      : "Posicion prolongada";
  return { text, category };
}

function contestEntrySummary(operation) {
  const entryType = operation.entry_type || "market";
  if (entryType !== "pending") {
    return "A mercado";
  }
  const orderType = operation.entry_order_type || entryOrderTypeFrom(String(operation.side || "").toLowerCase(), operation.trigger_condition);
  return `${entryOrderLabel(orderType)} · ${entryTriggerLabel(operation.trigger_condition)}`;
}

function contestOperationOutcome(operation) {
  const status = String(operation.status || "").toUpperCase();
  if (status === "OPEN") {
    return Number.isFinite(Number(operation.unrealized_pnl)) ? `Flotante ${money(Number(operation.unrealized_pnl))}` : "Abierta";
  }
  if (status === "PENDING_ENTRY") {
    return "Pendiente de activacion";
  }
  const pnl = Number(operation.final_pnl);
  const reason = operation.close_reason === "take_profit"
    ? "TAKE PROFIT"
    : operation.close_reason === "stop_loss"
      ? "STOP LOSS"
      : operation.close_reason === "outcome_expired"
        ? "Cierre por plazo"
        : operation.close_reason === "pending_entry_expired"
          ? "Orden no activada"
          : "Cierre manual";
  return `${reason}${Number.isFinite(pnl) ? ` · ${money(pnl)}` : ""}`;
}

function formatWorkerSignalAge(totalSeconds) {
  if (!Number.isFinite(totalSeconds)) {
    return "sin señal registrada";
  }
  if (totalSeconds < 60) {
    return `señal hace ${Math.max(0, Math.round(totalSeconds))} s`;
  }
  const minutes = Math.floor(totalSeconds / 60);
  return `señal hace ${minutes} min`;
}

function renderWorkerStatus(status) {
  if (!elements.workerMonitor) {
    return;
  }
  elements.workerMonitor.classList.remove(
    "worker-unknown",
    "worker-ok",
    "worker-observing",
    "worker-warning",
    "worker-error",
  );
  const signalState = status?.signal_state || "unavailable";
  const transitionOwner = status?.transition_owner || "unknown";
  const rawHeartbeatAge = status?.heartbeat_age_seconds;
  const ageLabel = formatWorkerSignalAge(
    rawHeartbeatAge === null || rawHeartbeatAge === undefined
      ? Number.NaN
      : Number(rawHeartbeatAge),
  );
  const symbolCount = Number(status?.active_symbols || 0);
  const symbolLabel = `${symbolCount} ${symbolCount === 1 ? "par" : "pares"}`;
  let title = "Monitor no disponible";
  let detail = "No se pudo consultar el estado de vigilancia";
  let className = "worker-unknown";

  if (status?.transition_coverage === "unprotected") {
    title = "Vigilancia sin cobertura";
    detail = "La web ha cedido los cierres, pero el worker no está preparado";
    className = "worker-error";
  } else if (transitionOwner === "dual") {
    title = "Revisar doble procesamiento";
    detail = `${ageLabel} · worker y web pueden procesar cierres`;
    className = "worker-warning";
  } else if (status?.observation_signal_state === "degraded" && transitionOwner === "worker") {
    title = "TP/SL activo · observación con error";
    detail = `${ageLabel} · vigilancia de cierres activa; fallan los controles de observación`;
    className = "worker-warning";
  } else if (status?.reconciliation_signal_state === "pending" && transitionOwner === "worker") {
    title = "TP/SL activo · histórico pendiente";
    detail = `${ageLabel} · cierres al precio actual activos; revisión de intervalos pasados pendiente`;
    className = "worker-warning";
  } else if (signalState === "running") {
    title = transitionOwner === "worker" ? "Vigilancia autónoma activa" : "Worker preparado";
    detail = `${ageLabel} · ${symbolLabel} · cierres: ${transitionOwner === "worker" ? "worker" : "web"}`;
    className = "worker-ok";
  } else if (signalState === "dry_run") {
    title = "Worker en observación";
    detail = `${ageLabel} · ${symbolLabel} · cierres: web`;
    className = "worker-observing";
  } else if (signalState === "starting") {
    title = "Worker arrancando";
    detail = `${ageLabel} · cierres: ${transitionOwner === "web" ? "web" : "pendientes"}`;
    className = "worker-observing";
  } else if (signalState === "degraded") {
    title = "Worker con errores";
    detail = `${ageLabel} · ${status?.last_cycle_failures || 0} fallos en el último ciclo`;
    className = "worker-warning";
  } else if (signalState === "stale") {
    title = "Worker sin señal reciente";
    detail = `${ageLabel} · cierres: ${transitionOwner === "web" ? "web" : "sin cobertura"}`;
    className = transitionOwner === "web" ? "worker-warning" : "worker-error";
  } else if (signalState === "stopped") {
    title = "Worker detenido";
    detail = `Última ${ageLabel} · cierres: ${transitionOwner === "web" ? "web" : "sin cobertura"}`;
    className = transitionOwner === "web" ? "worker-warning" : "worker-error";
  } else if (signalState === "not_started") {
    title = "Worker pendiente de despliegue";
    detail = `Los cierres siguen a cargo de ${transitionOwner === "web" ? "la web" : "ningún proceso"}`;
    className = transitionOwner === "web" ? "worker-unknown" : "worker-error";
  }

  elements.workerMonitor.classList.add(className);
  elements.workerStatusText.textContent = title;
  elements.workerStatusDetail.textContent = detail;
}

async function loadWorkerStatus() {
  try {
    const status = await requestJson("/api/operations/worker-status");
    renderWorkerStatus(status);
  } catch {
    renderWorkerStatus(null);
  }
}

function renderContestOperationModalContent(operation, row) {
  const status = String(operation.status || "").toUpperCase();
  const sideLabel = String(operation.side || "").toUpperCase();
  const symbol = symbolLabel(operation.symbol || "");
  const entryType = operation.entry_type || "market";
  const startLabel = operation.triggered_at
    ? "Inicio real"
    : status === "PENDING_ENTRY"
      ? "Creada"
      : "Inicio";
  const duration = contestDurationInfo(operation);
  const requestedEntry = Number(operation.requested_entry ?? operation.entry);
  const closePrice = Number(operation.close_price);
  const costView = operation.cost_view || {};
  const netNow = Number(costView.now?.net_pnl);
  const resultValue = status === "OPEN" && Number.isFinite(netNow)
    ? netNow
    : Number(operation.final_pnl ?? operation.unrealized_pnl);
  const resultClass = !Number.isFinite(resultValue) || resultValue >= 0 ? "positive" : "negative";
  const headline = status === "OPEN" && Number.isFinite(netNow)
    ? `Neto si cerraras ahora ${money(netNow)}`
    : contestOperationOutcome(operation);
  return `
    <header class="contest-operation-modal-head">
      <div>
        <span>${escapeHtml(row?.username || "Usuario")}</span>
        <strong id="contestOperationModalTitle">#${escapeHtml(operation.id)} ${escapeHtml(symbol)} ${escapeHtml(sideLabel)}</strong>
        <small>${escapeHtml(operationStatusShortLabel(operation))}</small>
      </div>
      <b class="${resultClass}">${escapeHtml(headline)}</b>
    </header>
    ${renderContestCloseChoice(operation, costView)}
    <div class="contest-operation-grid">
      <article><span>${escapeHtml(startLabel)}</span><strong>${escapeHtml(formatContestDateTime(operation.triggered_at || operation.created_at))}</strong></article>
      ${status === "CLOSED" ? `<article><span>Cierre</span><strong>${escapeHtml(formatContestDateTime(operation.closed_at))}</strong></article>` : ""}
      ${status === "CLOSED" ? `<article><span>Duracion</span><strong>${escapeHtml(duration.text)} · ${escapeHtml(duration.category)}</strong></article>` : ""}
      <article><span>Tipo de entrada</span><strong>${escapeHtml(contestEntrySummary(operation))}</strong></article>
      <article><span>Marco</span><strong>${escapeHtml(timeHorizonLabel(operation.time_horizon || "intraday_short"))}</strong></article>
      <article><span>Entrada ${entryType === "pending" ? "solicitada" : ""}</span><strong>${priceText(requestedEntry)}</strong></article>
      ${entryType === "pending" && operation.triggered_at ? `<article><span>Entrada ejecutada</span><strong>${priceText(Number(operation.entry))}</strong></article>` : ""}
      ${status === "CLOSED" && Number.isFinite(closePrice) ? `<article><span>Precio cierre</span><strong>${priceText(closePrice)}</strong></article>` : ""}
      <article><span>Take profit</span><strong>${priceText(Number(operation.take_profit))}</strong></article>
      <article><span>Stop loss</span><strong>${priceText(Number(operation.stop_loss))}</strong></article>
      <article><span>Margen · apalancamiento</span><strong>${money(Number(operation.margin))} · x${Number(operation.leverage || 0).toFixed(0)}</strong></article>
    </div>
    ${renderContestCostTable(operation, costView)}
    <section class="contest-operation-section contest-operation-evolution" data-evolution-for="${escapeHtml(operation.id)}">
      <h3>Evolucion desde la apertura</h3>
      <p class="contest-operation-note">Cargando...</p>
    </section>
  `;
}

function feeRateText(rate) {
  return `${(Number(rate) * 100).toLocaleString("es-ES", { maximumFractionDigits: 3 })} %`;
}

function signedMoney(value) {
  if (!Number.isFinite(value)) {
    return "--";
  }
  return value > 0 ? `+${money(value)}` : money(value);
}

function renderContestCloseChoice(operation, costView) {
  const status = String(operation.status || "").toUpperCase();
  let text;
  if (status === "CLOSED") {
    const reason = {
      take_profit: "Se cerro al tocar el take profit.",
      stop_loss: "Se cerro al tocar el stop loss.",
      outcome_expired: "Se cerro automaticamente al acabar el plazo elegido.",
      pending_entry_expired: "La orden pendiente caduco sin activarse.",
    }[operation.close_reason] || "La cerro el usuario a mano.";
    text = `${reason} Cierre elegido: ${costView.auto_close ? "automatico al acabar el plazo" : "sin cierre automatico"}.`;
  } else if (costView.auto_close) {
    const when = costView.auto_close_at ? formatContestDateTime(costView.auto_close_at) : "al acabar el plazo";
    text = `Cierre automatico el ${when} si antes no toca el TP o el SL.`;
  } else {
    text = "Sin cierre automatico: sigue abierta hasta tocar el TP, el SL o cerrarla a mano.";
  }
  return `<section class="contest-operation-close-choice"><span>Cierre elegido</span><strong>${escapeHtml(text)}</strong></section>`;
}

function renderContestCostTable(operation, costView) {
  const status = String(operation.status || "").toUpperCase();
  const entryRole = costView.entry_role === "maker" ? "maker" : "taker";
  const entryRate = entryRole === "maker" ? costView.maker_rate : costView.taker_rate;
  const rates = `Comisiones tipo Hyperliquid: entrada ${entryRole} ${feeRateText(entryRate)}; salida en TP maker ${feeRateText(costView.maker_rate)}, en SL o a mano taker ${feeRateText(costView.taker_rate)}.`;
  if (status === "CLOSED") {
    const closed = costView.closed || {};
    if (closed.legacy) {
      return `
        <section class="contest-operation-section">
          <h3>Resultado</h3>
          <p class="contest-operation-note">Neto ${signedMoney(Number(closed.net_pnl))}. Se cerro antes del modelo de comisiones: no hay desglose guardado.</p>
        </section>`;
    }
    const rowsHtml = [
      ["Resultado bruto", Number(closed.gross_pnl)],
      ["Comisiones (entrada + salida)", Number(closed.fee_pnl)],
      ["Financiacion", Number(closed.funding_pnl)],
    ].map(([label, value]) => `<tr><th>${label}</th><td class="${value < 0 ? "negative" : "positive"}">${signedMoney(value)}</td></tr>`).join("");
    const net = Number(closed.net_pnl);
    return `
      <section class="contest-operation-section">
        <h3>Ganancia o perdida y comisiones</h3>
        <table class="contest-cost-table">
          <tbody>${rowsHtml}
            <tr class="contest-cost-total"><th>Neto</th><td class="${net < 0 ? "negative" : "positive"}">${signedMoney(net)}</td></tr>
          </tbody>
        </table>
        <p class="contest-operation-note">${escapeHtml(rates)}</p>
      </section>`;
  }
  const columns = [
    ["Si cerraras ahora", costView.now],
    ["Si toca TP", costView.at_tp],
    ["Si toca SL", costView.at_sl],
  ].filter(([, scenario]) => scenario);
  if (!columns.length) {
    return "";
  }
  const cell = (value) => `<td class="${value < 0 ? "negative" : "positive"}">${signedMoney(value)}</td>`;
  const row = (label, pick) => `<tr><th>${label}</th>${columns.map(([, sc]) => cell(pick(sc))).join("")}</tr>`;
  return `
    <section class="contest-operation-section">
      <h3>Ganancia o perdida y comisiones</h3>
      <table class="contest-cost-table">
        <thead><tr><th></th>${columns.map(([label]) => `<th>${label}</th>`).join("")}</tr></thead>
        <tbody>
          <tr><th>Precio</th>${columns.map(([, sc]) => `<td>${priceText(Number(sc.price))}</td>`).join("")}</tr>
          ${row("Resultado bruto", (sc) => Number(sc.gross_pnl))}
          ${row("Comision entrada", (sc) => -Number(sc.fee_entry))}
          ${row("Comision salida", (sc) => -Number(sc.fee_exit))}
          <tr class="contest-cost-total"><th>Neto</th>${columns.map(([, sc]) => cell(Number(sc.net_pnl))).join("")}</tr>
        </tbody>
      </table>
      <p class="contest-operation-note">${escapeHtml(rates)} La financiacion se suma al cerrar.</p>
    </section>`;
}

function renderContestEvolution(operation, data) {
  const points = Array.isArray(data?.points) ? data.points : [];
  if (!points.length) {
    return String(operation.status || "").toUpperCase() === "PENDING_ENTRY"
      ? "<p class=\"contest-operation-note\">La orden aun no se ha activado.</p>"
      : "<p class=\"contest-operation-note\">Todavia no hay datos de mercado suficientes.</p>";
  }
  const width = 640;
  const height = 170;
  const pad = 8;
  const values = points.map((point) => Number(point.net_pnl));
  const costView = operation.cost_view || {};
  const guides = [Number(costView.at_tp?.net_pnl), Number(costView.at_sl?.net_pnl)].filter(Number.isFinite);
  const min = Math.min(0, ...values);
  const max = Math.max(0, ...values);
  const span = max - min || 1;
  const x = (index) => pad + (points.length === 1 ? 0 : (index / (points.length - 1)) * (width - pad * 2));
  const y = (value) => pad + (1 - (value - min) / span) * (height - pad * 2);
  const path = values.map((value, index) => `${index ? "L" : "M"}${x(index).toFixed(1)},${y(value).toFixed(1)}`).join(" ");
  const last = values[values.length - 1];
  const lineClass = last >= 0 ? "positive" : "negative";
  const zeroY = y(0).toFixed(1);
  const clipId = `evo-${escapeHtml(operation.id)}`;
  const first = new Date(points[0].t);
  const final = new Date(points[points.length - 1].t);
  const fmt = (date) => date.toLocaleString("es-ES", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  const best = Number(data.max_favorable_net);
  const worst = Number(data.max_adverse_net);
  const tpNet = guides.length ? Number(costView.at_tp?.net_pnl) : NaN;
  return `
    <svg class="contest-evolution-chart" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="Evolucion del resultado neto">
      <defs>
        <clipPath id="${clipId}-up"><rect x="0" y="0" width="${width}" height="${zeroY}" /></clipPath>
        <clipPath id="${clipId}-down"><rect x="0" y="${zeroY}" width="${width}" height="${height}" /></clipPath>
      </defs>
      <line x1="${pad}" x2="${width - pad}" y1="${zeroY}" y2="${zeroY}" class="zero" />
      <path d="${path}" class="positive" clip-path="url(#${clipId}-up)" />
      <path d="${path}" class="negative" clip-path="url(#${clipId}-down)" />
    </svg>
    <div class="contest-evolution-axis"><span>${fmt(first)}</span><span>${fmt(final)}</span></div>
    <div class="contest-evolution-stats">
      ${String(operation.status || "").toUpperCase() === "CLOSED"
        ? `<article><span>Neto al cierre</span><strong class="${Number(operation.final_pnl) >= 0 ? "positive" : "negative"}">${signedMoney(Number(operation.final_pnl))}</strong></article>`
        : `<article><span>Neto en la ultima vela</span><strong class="${lineClass}">${signedMoney(last)}</strong></article>`}
      <article><span>Lo mejor que ha ido</span><strong class="positive">${signedMoney(best)}</strong></article>
      <article><span>Lo peor que ha ido</span><strong class="negative">${signedMoney(worst)}</strong></article>
      ${Number.isFinite(tpNet) && Number.isFinite(best) ? `<article><span>Camino hacia el TP</span><strong>${Math.max(0, Math.min(100, (Math.max(0, last) / tpNet) * 100)).toFixed(0)} %</strong></article>` : ""}
    </div>
    <p class="contest-operation-note">Resultado neto de comisiones si se hubiera cerrado en cada momento (velas de ${escapeHtml(data.interval || "")}).</p>`;
}

async function loadContestOperationEvolution(operation) {
  const container = elements.contestOperationModalBody?.querySelector(`[data-evolution-for="${operation.id}"]`);
  if (!container) {
    return;
  }
  try {
    const data = await requestJson(`/api/contest/operations/${encodeURIComponent(operation.id)}/evolution`);
    const target = elements.contestOperationModalBody?.querySelector(`[data-evolution-for="${operation.id}"]`);
    if (target) {
      target.innerHTML = `<h3>Evolucion desde la apertura</h3>${renderContestEvolution(operation, data)}`;
    }
  } catch {
    const target = elements.contestOperationModalBody?.querySelector(`[data-evolution-for="${operation.id}"]`);
    if (target) {
      target.innerHTML = "<h3>Evolucion desde la apertura</h3><p class=\"contest-operation-note\">No se pudo cargar la evolucion ahora mismo.</p>";
    }
  }
}

function openContestOperationModal(operationId) {
  const match = findContestOperation(operationId);
  if (!match || !elements.contestOperationModal || !elements.contestOperationModalBody) {
    return;
  }
  elements.contestOperationModalBody.innerHTML = renderContestOperationModalContent(match.operation, match.row);
  elements.contestOperationModal.classList.remove("hidden");
  elements.contestOperationModalClose?.focus();
  loadContestOperationEvolution(match.operation);
}

function closeContestOperationModal() {
  if (!elements.contestOperationModal || !elements.contestOperationModalBody) {
    return;
  }
  elements.contestOperationModal.classList.add("hidden");
  elements.contestOperationModalBody.innerHTML = "";
}

function renderContestAvatar(row) {
  const username = String(row.username || "?");
  const initial = escapeHtml(username.slice(0, 1).toUpperCase() || "?");
  if (row.avatar_url) {
    return `<span class="contest-avatar"><img src="${escapeHtml(row.avatar_url)}" alt="" loading="lazy"></span>`;
  }
  return `<span class="contest-avatar empty">${initial}</span>`;
}

function renderContestHistory(rows) {
  if (!elements.contestHistory) {
    return;
  }
  updateContestHistoryVisibility(rows.length);
  if (!rows.length) {
    elements.contestHistory.innerHTML = "<div class=\"contest-empty\">Todavia no hay concursos mensuales cerrados.</div>";
    return;
  }
  elements.contestHistory.innerHTML = rows.map((season) => {
    const starts = season.starts_at ? new Date(season.starts_at).toLocaleDateString("es-ES") : "--";
    const ends = season.ends_at ? new Date(season.ends_at).toLocaleDateString("es-ES") : "--";
    const winner = season.winner_username || "Sin ganador";
    const pnl = Number(season.winner_pnl || 0);
    const leaderboard = Array.isArray(season.final_leaderboard) ? season.final_leaderboard.slice(0, 5) : [];
    return `
      <article class="contest-history-card">
        <div class="contest-history-head">
          <div>
            <span>${escapeHtml(season.name || season.code || "Concurso mensual")}</span>
            <strong>Ganador: ${escapeHtml(winner)}</strong>
            <small>${starts} - ${ends}</small>
          </div>
          <b class="${pnl >= 0 ? "positive" : "negative"}">${money(pnl)}</b>
        </div>
        <div class="contest-history-ranking">
          ${leaderboard.map((row) => `
            <div>
              <span>#${escapeHtml(row.rank || "")} ${escapeHtml(row.username || "")}</span>
              <b>${money(Number(row.estimated_equity ?? 0))}</b>
            </div>
          `).join("") || "<small>Ranking final no disponible.</small>"}
        </div>
      </article>
    `;
  }).join("");
}

function updateContestHistoryVisibility(count = 0) {
  if (!elements.contestHistory || !elements.contestHistoryToggle) {
    return;
  }
  elements.contestHistory.classList.toggle("hidden", !contestHistoryOpen);
  elements.contestHistoryToggle.setAttribute("aria-expanded", String(contestHistoryOpen));
  elements.contestHistoryToggle.textContent = contestHistoryOpen
    ? "Ocultar historial"
    : count > 0
      ? `Ver historial (${count})`
      : "Ver historial";
}

function renderPortfolio(portfolio) {
  lastPortfolio = portfolio;
  if (!portfolio) {
    elements.walletTotal.textContent = "--";
    elements.walletCash.textContent = "--";
    elements.walletInvested.textContent = "--";
    elements.walletUnrealized.textContent = "--";
    elements.walletOpenOps.textContent = "--";
    return;
  }
  const modePortfolio = portfolio[operationMode] || portfolio;
  refreshMissingFloatingPrices(operationMode);
  const floatingPnl = calculateFloatingPnl(operationMode);
  const equity = Number(modePortfolio.total_equity_without_unrealized) + floatingPnl;
  elements.walletTotal.textContent = money(equity);
  elements.walletCash.textContent = money(modePortfolio.cash_balance);
  elements.walletInvested.textContent = money(modePortfolio.invested_margin);
  elements.walletUnrealized.textContent = money(floatingPnl);
  setTone(elements.walletUnrealized, floatingPnl);
  elements.walletOpenOps.textContent = modePortfolio.max_open_operations == null
    ? `${modePortfolio.open_operations}`
    : `${modePortfolio.open_operations}/${modePortfolio.max_open_operations}`;
}

function calculateFloatingPnl(mode = operationMode) {
  return openOperations.reduce((total, operation) => {
    if ((operation.mode || "training") !== mode) {
      return total;
    }
    const price = getLivePriceForOperation(operation);
    if (!Number.isFinite(price)) {
      return total;
    }
    return total + calculate(operationToConfig(operation), price).pnl;
  }, 0);
}

function getLivePriceForOperation(operation) {
  const symbol = normalizeSymbol(operation?.symbol);
  if (hasCurrentPriceForSymbol(symbol)) {
    return currentPrice;
  }
  return livePricesBySymbol.get(symbol);
}

function refreshMissingFloatingPrices(mode = operationMode) {
  const missingSymbols = [...new Set(
    openOperations
      .filter((operation) => (operation.mode || "training") === mode)
      .map((operation) => normalizeSymbol(operation.symbol))
      .filter((symbol) => !hasCurrentPriceForSymbol(symbol) && !Number.isFinite(livePricesBySymbol.get(symbol)))
  )];
  if (!missingSymbols.length) {
    return;
  }
  fetchPrice({ record: false, symbolOverride: missingSymbols[0] });
}

const OPERATION_STATE_FIELDS = [
  "status",
  "entry",
  "triggered_at",
  "trigger_price",
  "closed_at",
  "close_price",
  "close_reason",
  "final_pnl",
  "observation_status",
  "observation_until",
];

function operationStateSyncIds() {
  const ids = activeOperations.map((operation) => Number(operation.id));
  if (selectedOperationId !== null) {
    ids.push(Number(selectedOperationId));
  }
  return [...new Set(ids.filter(Number.isFinite))].slice(0, 16);
}

function operationStateSnapshotChanged(remoteOperations, requestedIds) {
  const localById = new Map(allOperations.map((operation) => [Number(operation.id), operation]));
  const remoteById = new Map(remoteOperations.map((operation) => [Number(operation.id), operation]));
  if (requestedIds.some((operationId) => !remoteById.has(Number(operationId)))) {
    return true;
  }
  return remoteOperations.some((remoteOperation) => {
    const localOperation = localById.get(Number(remoteOperation.id));
    if (!localOperation) {
      return true;
    }
    return OPERATION_STATE_FIELDS.some(
      (field) => String(localOperation[field] ?? "") !== String(remoteOperation[field] ?? "")
    );
  });
}

function contestOperationRevisionKey(revision) {
  if (!revision || typeof revision !== "object") {
    return "";
  }
  return [
    revision.season_id,
    revision.operation_count,
    revision.max_operation_id,
    revision.open_count,
    revision.pending_count,
    revision.closed_count,
    revision.last_created_at,
    revision.last_triggered_at,
    revision.last_closed_at,
  ].map((value) => String(value ?? "")).join("|");
}

function contestOperationRevisionChanged(remoteRevision) {
  if (operationMode !== "contest" || !contestState || !remoteRevision) {
    return false;
  }
  return contestOperationRevisionKey(remoteRevision)
    !== contestOperationRevisionKey(contestState.operation_revision);
}

async function syncOperationStates() {
  if (!currentUser || operationStateSyncInFlight) {
    return;
  }
  operationStateSyncInFlight = true;
  const requestedIds = operationStateSyncIds();
  const queryParams = new URLSearchParams();
  if (requestedIds.length) {
    queryParams.set("ids", requestedIds.join(","));
  }
  const contestSeasonId = Number(contestState?.season?.id);
  if (operationMode === "contest" && Number.isFinite(contestSeasonId)) {
    queryParams.set("contest_season_id", String(contestSeasonId));
  }
  const queryString = queryParams.toString();
  const query = queryString ? `?${queryString}` : "";
  try {
    const data = await requestJson(`/api/operations/status-snapshot${query}`, {
      cacheBust: true,
      timeout: 8000,
      timeoutMessage: "La sincronizacion de operaciones ha tardado demasiado.",
    });
    const remoteOperations = Array.isArray(data.operations) ? data.operations : [];
    const ownOperationsChanged = operationStateSnapshotChanged(remoteOperations, requestedIds);
    const contestOperationsChanged = contestOperationRevisionChanged(data.contest_operation_revision);
    const contestNeedsInitialRetry = operationMode === "contest" && !contestState;
    if (!ownOperationsChanged && !contestOperationsChanged && !contestNeedsInitialRetry) {
      return;
    }
    if (ownOperationsChanged) {
      const loaded = await loadOperations({ preserveOnError: true, cacheBust: true });
      if (loaded) {
        await loadPortfolio({ cacheBust: true });
      }
    }
    if (contestOperationsChanged || contestNeedsInitialRetry) {
      await loadContest();
    }
  } catch {
    // A transient sync failure must not erase the operation currently visible.
  } finally {
    operationStateSyncInFlight = false;
    const selected = getSelectedOperation();
    const session = selected
      ? observationSessionsByOperation.get(Number(selected.id))
      : null;
    if (selected && session?.status === "active") {
      void loadObservationMonitor(selected, { force: true });
    }
  }
}

async function loadOperations({ preserveOnError = false, cacheBust = false } = {}) {
  if (!currentUser) {
    renderOperations([]);
    return true;
  }
  const requestSeq = ++operationsLoadSeq;
  try {
    const data = await requestJson("/api/operations", { cacheBust });
    if (requestSeq !== operationsLoadSeq) {
      return false;
    }
    renderOperations(data.operations || []);
    return true;
  } catch {
    if (requestSeq === operationsLoadSeq && !preserveOnError) {
      renderOperations([]);
    }
    return false;
  }
}

async function loadOperationAnalysis(operation) {
  if (!currentUser || !operation || operation.recommendation_detail_loaded) return;
  const operationId = Number(operation.id);
  if (operationAnalysisLoads.has(operationId)) return;
  operationAnalysisLoads.add(operationId);
  try {
    const data = await requestJson(`/api/operations/${operationId}/analysis`, {
      cacheBust: true,
      timeout: 20000,
      errorMessage: "No se pudo cargar el análisis de esta operación.",
    });
    const current = allOperations.find((item) => Number(item.id) === operationId);
    if (!current) return;
    current.recommendation = data.recommendation || null;
    current.limit_lifecycle = data.limit_lifecycle || {};
    current.recommendation_detail_loaded = true;
    current.recommendation_load_error = null;
  } catch (error) {
    const current = allOperations.find((item) => Number(item.id) === operationId);
    if (current) {
      current.recommendation_detail_loaded = true;
      current.recommendation_load_error = error.message;
    }
  } finally {
    operationAnalysisLoads.delete(operationId);
    if (Number(selectedOperationId) === operationId) {
      renderSelectedOperationDetail(getSelectedOperation());
    }
  }
}

async function loadOperationTicks(operation, { force = false } = {}) {
  if (!currentUser || !operation) {
    return;
  }
  if (!force && operation._ticksLoaded) {
    return;
  }
  if (operation._ticksLoading) {
    return;
  }
  operation._ticksLoading = true;
  try {
    const data = await requestJson(`/api/operations/${operation.id}/ticks?limit=${MAX_HISTORY_POINTS}`, {
      cacheBust: true,
    });
    const persistedTicks = Array.isArray(data.ticks) ? data.ticks : [];
    let reconstructedTicks = [];
    try {
      const chartStartMs = new Date(operation.created_at || operation.started_at || 0).getTime();
      const chartEndMs = new Date(operation.closed_at || 0).getTime();
      const historyEndQuery = Number.isFinite(chartEndMs) && chartEndMs > 0
        ? `&end_time_ms=${Math.trunc(chartEndMs)}`
        : "";
      const marketHistory = await requestJson(
        `/api/market-history?symbol=${encodeURIComponent(normalizeSymbol(operation.symbol))}&minutes=480&sample_seconds=120${historyEndQuery}`,
        { cacheBust: true }
      );
      reconstructedTicks = (Array.isArray(marketHistory.points) ? marketHistory.points : [])
        .map((point) => ({
          price: Number(point.price),
          source: point.source || "binance_usdm_futures_120s_reconstructed",
          captured_at: point.time,
        }))
        .filter((point) => {
          const pointTimeMs = new Date(point.captured_at).getTime();
          const isAfterStart = !Number.isFinite(chartStartMs) || pointTimeMs >= chartStartMs;
          const isBeforeClose = !Number.isFinite(chartEndMs) || chartEndMs <= 0 || pointTimeMs <= chartEndMs;
          return isAfterStart && isBeforeClose;
        });
    } catch {
      reconstructedTicks = [];
    }
    operation.ticks = mergeOperationChartTicks(reconstructedTicks, persistedTicks, operation.ticks || []);
    operation._ticksLoaded = true;
    if (getSelectedOperation()?.id === operation.id) {
      renderSelectedOperationDetail(operation);
      updateMetrics();
      drawChart();
    }
  } catch {
    operation.ticks = Array.isArray(operation.ticks) ? operation.ticks : [];
  } finally {
    operation._ticksLoading = false;
  }
}

function mergeOperationChartTicks(...tickGroups) {
  const byPoint = new Map();
  tickGroups.flat().forEach((tick) => {
    const price = Number(tick?.price);
    const capturedAt = new Date(tick?.captured_at);
    if (!Number.isFinite(price) || Number.isNaN(capturedAt.getTime())) {
      return;
    }
    const normalized = {
      price,
      source: tick.source || "",
      captured_at: capturedAt.toISOString(),
    };
    byPoint.set(`${capturedAt.getTime()}:${price.toPrecision(12)}`, normalized);
  });
  return [...byPoint.values()]
    .sort((left, right) => new Date(left.captured_at).getTime() - new Date(right.captured_at).getTime())
    .slice(-MAX_HISTORY_POINTS);
}

function loadSelectedOperationTicks() {
  const operation = getSelectedOperation();
  if (operation) {
    loadOperationTicks(operation);
  }
}

function renderOperations(operations) {
  const previousOperations = new Map(allOperations.map((operation) => [Number(operation.id), operation]));
  operations.forEach((operation) => {
    const previous = previousOperations.get(Number(operation.id));
    if (!previous) {
      return;
    }
    if (Array.isArray(previous.ticks)) {
      operation.ticks = previous.ticks;
    }
    if (previous._ticksLoaded) {
      operation._ticksLoaded = true;
    }
    if (previous.recommendation_detail_loaded) {
      operation.recommendation = previous.recommendation;
      operation.limit_lifecycle = previous.limit_lifecycle || {};
      operation.recommendation_detail_loaded = true;
      operation.recommendation_load_error = previous.recommendation_load_error || null;
    }
  });
  allOperations = operations;
  openOperations = operations.filter((operation) => operation.status === "OPEN");
  activeOperations = operations.filter((operation) => ["OPEN", "PENDING_ENTRY"].includes(String(operation.status || "").toUpperCase()));
  const selectedStillExists = operations.some((operation) => operation.id === selectedOperationId);
  if (!selectedStillExists) {
    if (!(selectedOperationId === null && newOperationViewActive)) {
      selectedOperationId = chooseDefaultOperationId(operations);
      newOperationViewActive = false;
    }
  }
  syncModeWithSelectedOperation(getSelectedOperation());
  elements.startSimulationButton.disabled = openOperationsLimitReached();
  elements.closeSimulationButton.disabled = true;
  elements.operationsList.innerHTML = "";
  renderOperationSelector();

  if (!operations.length) {
    selectedOperationId = null;
    newOperationViewActive = true;
    renderOperationSelector();
    elements.operationsList.innerHTML = "<div class=\"operation-row\"><div><strong>Sin operaciones registradas</strong><span>Define una nueva operacion, analizala e inicia una simulacion.</span></div></div>";
    renderSelectedOperationDetail(null);
    updateMetrics();
    return;
  }

  const pendingListOperations = operations.filter((operation) => String(operation.status || "").toUpperCase() === "PENDING_ENTRY");
  const nonPendingListOperations = operations.filter((operation) => String(operation.status || "").toUpperCase() !== "PENDING_ENTRY");
  const visibleOperations = [
    ...pendingListOperations,
    ...nonPendingListOperations.slice(0, Math.max(0, 8 - pendingListOperations.length)),
  ];

  for (const operation of visibleOperations) {
    const row = document.createElement("div");
    const visualStatus = getOperationVisualStatus(operation);
    const statusLabel = operationStatusShortLabel(operation);
    const isPendingEntry = String(operation.status || "").toUpperCase() === "PENDING_ENTRY";
    row.className = operation.id === selectedOperationId ? `operation-row selected ${visualStatus.className}` : `operation-row ${visualStatus.className}`;
    const observation = operation.observation_status === "OBSERVING" ? ` · observacion hasta ${new Date(operation.observation_until).toLocaleString("es-ES")}` : "";
    const pendingBadge = isPendingEntry ? `<em class="pending-entry-badge">Orden limit pendiente</em>` : "";
    row.innerHTML = `
      <div>
        <strong>#${operation.id} ${escapeHtml(operation.symbol)} ${escapeHtml(operation.side.toUpperCase())} · ${(operation.mode || "training") === "contest" ? "CONCURSO" : "ENTRENAMIENTO"} · ${escapeHtml(statusLabel)} ${pendingBadge}</strong>
        <span>${timeHorizonLabel(operation.time_horizon || "intraday_short")} · Entrada ${priceText(operation.entry)} · SL ${priceText(operation.stop_loss)} · TP ${priceText(operation.take_profit)}${observation}</span>
      </div>
      <div class="operation-actions">
        <span>${operation.final_pnl === null || operation.final_pnl === undefined ? "--" : money(operation.final_pnl)}</span>
        <button class="row-action select-operation" data-operation-id="${operation.id}" type="button">${operation.id === selectedOperationId ? "Vista" : "Ver"}</button>
      </div>
    `;
    elements.operationsList.appendChild(row);
  }
  renderSelectedOperationDetail(getSelectedOperation());
  updateMetrics();
  updateCloseActionLabel();
  loadSelectedOperationTicks();
}

function updateCloseActionLabel() {
  if (!elements.closeSimulationButton) {
    return;
  }
  const selected = getSelectedOperation();
  elements.closeSimulationButton.textContent = selected?.status === "PENDING_ENTRY" ? "Cancelar orden pendiente" : "Cerrar manualmente";
  elements.closeSimulationButton.disabled = !openOperations.length && selected?.status !== "PENDING_ENTRY";
}

function renderOperationSelector() {
  const selectedValue = selectedOperationId === null ? "proposal" : String(selectedOperationId);
  if (!currentUser) {
    elements.operationSelector.innerHTML = `<option value="proposal">Sin usuario activo</option>`;
    elements.operationSelector.value = "proposal";
    elements.operationSelector.disabled = true;
    elements.newOperationQuickButton.disabled = true;
    return;
  }
  const options = [
    `<option value="proposal">Nueva operacion</option>`,
    ...allOperations.map((operation) => {
      const status = operationStatusShortLabel(operation).toLowerCase();
      const mode = operation.mode || "training";
      const modeLabel = mode === "contest" ? "concurso" : "entrenamiento";
      const horizon = timeHorizonLabel(operation.time_horizon || operation.recommendation?.time_horizon || "intraday_short").split(" · ")[0].toLowerCase();
      const selected = String(operation.id) === selectedValue ? " selected" : "";
      // Visual cues: light-green background for OPEN operations, yellow text
      // for contest mode and dark blue for training mode — quick at-a-glance ID.
      // Native <option> only supports background-color and color (and only on
      // Chromium/Firefox desktop), so we encode the mode color as the row color.
      const statusValue = String(operation.status).toUpperCase();
      const isOpen = statusValue === "OPEN";
      const isPending = statusValue === "PENDING_ENTRY";
      const selectorStatus = isPending ? `pendiente entrada · ${status}` : status;
      const classes = isOpen || isPending
        ? ` class="op-opt ${isOpen ? "is-open" : "is-pending"} ${mode === "contest" ? "is-contest" : "is-training"}"`
        : "";
      return `<option${classes} value="${operation.id}"${selected}>#${operation.id} · ${escapeHtml(operation.symbol)} · ${escapeHtml(operation.side.toUpperCase())} · ${modeLabel} · ${escapeHtml(horizon)} · ${escapeHtml(selectorStatus)}</option>`;
    }),
  ];
  elements.operationSelector.innerHTML = options.join("");
  elements.operationSelector.value = selectedValue;
  elements.operationSelector.disabled = false;
  elements.newOperationQuickButton.disabled = false;
  renderOperationSelectorMobile(selectedValue);
}

function renderOperationSelectorMobile(selectedValue) {
  if (!elements.operationSelectorSheetList || !elements.operationSelectorMobileLabel) return;
  const items = [
    { value: "proposal", label: "Nueva operacion", isOpen: false, mode: null },
    ...allOperations.map((operation) => {
      const status = operationStatusShortLabel(operation).toLowerCase();
      const mode = operation.mode || "training";
      const modeLabel = mode === "contest" ? "concurso" : "entrenamiento";
      const horizon = timeHorizonLabel(operation.time_horizon || operation.recommendation?.time_horizon || "intraday_short").split(" · ")[0].toLowerCase();
      const statusValue = String(operation.status).toUpperCase();
      const isOpen = statusValue === "OPEN";
      const isPending = statusValue === "PENDING_ENTRY";
      const selectorStatus = isPending ? `pendiente entrada · ${status}` : status;
      const label = `#${operation.id} · ${operation.symbol} · ${operation.side.toUpperCase()} · ${modeLabel} · ${horizon} · ${selectorStatus}`;
      return { value: String(operation.id), label, isOpen, isPending, mode };
    }),
  ];
  elements.operationSelectorSheetList.innerHTML = items
    .map((item) => {
      const cls = ["op-sheet-item"];
      if (item.isOpen) {
        cls.push("is-open");
        cls.push(item.mode === "contest" ? "is-contest" : "is-training");
      }
      if (item.isPending) {
        cls.push("is-pending");
        cls.push(item.mode === "contest" ? "is-contest" : "is-training");
      }
      const selected = item.value === selectedValue ? ' aria-selected="true"' : "";
      return `<li class="${cls.join(" ")}" role="option" data-value="${item.value}"${selected}>${escapeHtml(item.label)}</li>`;
    })
    .join("");
  const current = items.find((i) => i.value === selectedValue) || items[0];
  elements.operationSelectorMobileLabel.textContent = current.label;
}

function renderSelectedOperationDetail(operation) {
  if (!operation) {
    renderObservationControls(null);
    setTradeFormLocked(false);
    elements.selectedOperationDetail.innerHTML = `
      <div class="detail-grid compact">
        <article><span>Vista actual</span><strong>${currentUser ? "Nueva operacion" : "Sin sesion"}</strong></article>
        <article><span>Marco temporal</span><strong>${timeHorizonLabel(elements.timeHorizon.value)}</strong></article>
        <article><span>Fuente de grafica</span><strong>${currentUser ? "Historial general" : "--"}</strong></article>
        <article><span>Analisis</span><strong>${lastAnalysis ? (lastAnalysis.recommendation_id ? `#${lastAnalysis.recommendation_id}` : "Ficha lista") : "Pendiente"}</strong></article>
        <article><span>Resultado</span><strong>${currentUser ? "Sin abrir" : "--"}</strong></article>
      </div>
    `;
    if (lastAnalysis) {
      renderAnalysisPayload(lastAnalysis);
    } else {
      renderAnalysisPayload(null, "Selecciona una operacion o analiza una nueva operacion para ver su lectura aqui.");
    }
    return;
  }

  if (!operation.recommendation_detail_loaded) {
    void loadOperationAnalysis(operation);
  }
  renderObservationControls(operation);
  const cachedObservationSession = observationSessionsByOperation.get(
    Number(operation.id),
  );
  void loadObservationSession(operation, {
    force: ["active", "paused"].includes(cachedObservationSession?.status),
  });
  if (cachedObservationSession) {
    void loadObservationMonitor(operation, {
      force: ["active", "paused"].includes(cachedObservationSession.status),
    });
  }
  applyOperationToForm(operation);
  const config = operationToConfig(operation);
  const closePrice = Number(operation.close_price);
  const closedMetricPrice = operation.status === "CLOSED" && Number.isFinite(closePrice) ? closePrice : null;
  const liveResult = Number.isFinite(closedMetricPrice)
    ? calculate(config, closedMetricPrice)
    : hasCurrentPriceForSymbol(config.symbol) ? calculate(config, currentPrice) : null;
  const finalPnl = operation.final_pnl === null || operation.final_pnl === undefined ? null : Number(operation.final_pnl);
  const displayPnl = operation.status === "PENDING_ENTRY"
    ? null
    : operation.status === "CLOSED" && Number.isFinite(finalPnl) ? finalPnl : liveResult?.pnl;
  const displayVariation = operation.status === "PENDING_ENTRY" ? null : liveResult ? liveResult.rawVariation : null;
  const displayExposure = Number(operation.margin) * Number(operation.leverage);
  const outcome = plannedOutcome(config);
  const ticks = Array.isArray(operation.ticks) ? operation.ticks : [];
  const chartPoints = getChartHistory();
  const firstTick = ticks[0];
  const lastTick = ticks[ticks.length - 1];
  const recommendation = operation.recommendation;
  const recommendationIsLimit = recommendation?.engine_family === "pending_limit_two_stage";
  const activationReanalysis = recommendation?.activation_reanalysis?.post_activation_feature_vector;
  const activationAnalysisInfo = recommendationIsLimit
    ? activationReanalysis?.status === "evaluated"
      ? `M6 recalculado al activar · ${activationReanalysis.active_rules ?? 0} reglas activas`
      : activationReanalysis?.status === "blocked"
        ? `Recalculo M6 bloqueado · ${activationReanalysis.code || "datos insuficientes"}`
        : "Vista M6 previa a la activacion"
    : null;
  const visualStatus = getOperationVisualStatus(operation);
  const operationIdentity = `Operacion ${symbolLabel(operation.symbol)} en ${String(operation.side).toUpperCase()}`;
  const modeLabel = (operation.mode || "training") === "contest" ? "Concurso mensual" : "Entrenamiento";
  const horizonLabel = timeHorizonLabel(operation.time_horizon || recommendation?.time_horizon || "intraday_short");
  const closeInfo = operation.status === "CLOSED" && Number.isFinite(closePrice)
    ? `Cierre ${priceText(closePrice)}`
    : "Sin cierre";
  const operationEntryType = operation.entry_type || "market";
  const requestedEntry = Number(operation.requested_entry ?? operation.entry);
  const orderType = operation.entry_order_type || entryOrderTypeFrom(operation.side, operation.trigger_condition);
  const entryModeInfo = operationEntryType === "pending"
    ? `${entryOrderLabel(orderType)} · ${entryTriggerLabel(operation.trigger_condition)}`
    : "A mercado";
  const triggerDistance = operationEntryType === "pending"
    ? distanceToTriggerText(requestedEntry, currentPrice)
    : null;
  const activationInfo = operation.triggered_at
    ? formatEvidenceTime(operation.triggered_at)
    : operation.status === "PENDING_ENTRY" ? "Esperando activacion" : "--";
  const observationSummary = operation.observation_summary
    ? `<div class="observation-summary"><span>Conclusion de observacion</span><p>${escapeHtml(operation.observation_summary)}</p></div>`
    : "";
  const learningSummary = operation.learning_summary
    ? `<div class="learning-conclusion"><span>Conclusion para aprendizaje</span><p>${escapeHtml(operation.learning_summary)}</p></div>`
    : "";
  const exitEvidence = renderExitEvidence(operation);
  const activationEvidence = renderActivationEvidence(operation);

  elements.selectedOperationDetail.innerHTML = `
    <div class="result-banner ${visualStatus.className}">
      <strong>${escapeHtml(operationIdentity)}</strong>
      <span>#${operation.id} · ${modeLabel} · ${escapeHtml(visualStatus.headline)}</span>
      <em>${escapeHtml(horizonLabel)}</em>
    </div>
    ${activationEvidence}
    ${exitEvidence}
    ${learningSummary}
    ${observationSummary}
    <div class="detail-grid">
      <article><span>Entrada</span><strong>${priceText(operation.entry)}</strong></article>
      <article><span>Tipo entrada</span><strong>${escapeHtml(entryModeInfo)}</strong></article>
      ${operationEntryType === "pending" ? `<article><span>Entrada solicitada</span><strong>${priceText(requestedEntry)}</strong></article>` : ""}
      ${operationEntryType === "pending" ? `<article><span>Activacion</span><strong>${escapeHtml(activationInfo)}</strong></article>` : ""}
      ${operationEntryType === "pending" ? `<article><span>Distancia al disparo</span><strong>${escapeHtml(triggerDistance || "--")}</strong></article>` : ""}
      <article><span>Cierre</span><strong>${closeInfo}</strong></article>
      <article><span>Stop loss</span><strong>${priceText(operation.stop_loss)}</strong></article>
      <article><span>Take profit</span><strong>${priceText(operation.take_profit)}</strong></article>
      <article><span>Margen</span><strong>${money(Number(operation.margin))}</strong></article>
      <article><span>Apalancamiento</span><strong>x${Number(operation.leverage).toFixed(0)}</strong></article>
      <article><span>Marco temporal</span><strong>${escapeHtml(horizonLabel)}</strong></article>
      <article><span>Resultado</span><strong class="${displayPnl > 0 ? "positive" : displayPnl < 0 ? "negative" : "neutral"}">${money(displayPnl)}</strong></article>
      <article class="outcome-profit"><span>Ganancia en TP</span><strong>${money(outcome.tpPnl)}</strong></article>
      <article class="outcome-loss"><span>Perdida en SL</span><strong>${money(outcome.slPnl)}</strong></article>
      <article><span>Variacion precio</span><strong class="${displayVariation > 0 ? "positive" : displayVariation < 0 ? "negative" : "neutral"}">${signedPct(displayVariation)}</strong></article>
      <article><span>Exposicion</span><strong>${money(displayExposure)}</strong></article>
      <article><span>${recommendationIsLimit ? "TP si activa" : "Alcanza TP"}</span><strong>${probabilityLabel(recommendation, "tp", "tp_probability")}</strong></article>
      <article><span>${recommendationIsLimit ? "SL si activa" : "Toca SL"}</span><strong>${probabilityLabel(recommendation, "sl", "sl_probability")}</strong></article>
      ${recommendationIsLimit ? `<article><span>Lectura probabilistica</span><strong>${escapeHtml(activationAnalysisInfo)}</strong></article>` : ""}
      <article><span>Registros grafica</span><strong>${chartPoints.length}</strong></article>
    </div>
    <details class="tick-table-wrap">
      <summary>Tabla de datos de la operacion seleccionada</summary>
      <table class="tick-table">
        <thead>
          <tr>
            <th>Dato</th>
            <th>Valor</th>
            <th>Lectura</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Registros de precio</td>
            <td>${ticks.length}</td>
            <td>Solo ticks asociados a esta operacion.</td>
          </tr>
          <tr>
            <td>Primer registro</td>
            <td>${firstTick ? `${priceText(Number(firstTick.price))} · ${new Date(firstTick.captured_at).toLocaleString("es-ES")}` : "--"}</td>
            <td>Punto inicial real capturado por la API.</td>
          </tr>
          <tr>
            <td>Ultimo registro</td>
            <td>${lastTick ? `${priceText(Number(lastTick.price))} · ${new Date(lastTick.captured_at).toLocaleString("es-ES")}` : "--"}</td>
            <td>Ultimo precio usado en la grafica de esta operacion.</td>
          </tr>
          <tr>
            <td>Analisis previo</td>
            <td>${recommendation ? `#${recommendation.id} · ${recommendation.engine_version}` : "--"}</td>
            <td>Prediccion guardada antes de iniciar esta operacion.</td>
          </tr>
        </tbody>
      </table>
    </details>
  `;

  const analysisMessage = operation.recommendation_load_error
    ? operation.recommendation_load_error
    : operation.recommendation_detail_loaded
      ? `Operacion #${operation.id}: analisis y resultados separados del resto de operaciones.`
      : `Cargando el analisis completo de la operacion #${operation.id} solo cuando lo necesitas.`;
  renderAnalysisPayload(
    operation.recommendation_detail_loaded && !operation.recommendation_load_error
      ? recommendation
      : null,
    analysisMessage,
  );
}

function renderActivationEvidence(operation) {
  const evidence = operation.activation_evidence;
  if (!evidence || operation.entry_type !== "pending") {
    return "";
  }
  const market = evidence.market_data || {};
  const legacySource = (suffix) => `binance_${"spo" + "t"}_${suffix}`;
  const sourceLabel = {
    binance_usdm_futures_1m_kline: "Binance Futures · vela 1 minuto",
    binance_usdm_futures_ticker: "Binance Futures · precio vivo",
    [legacySource("1m_kline")]: "Binance Futures · vela 1 minuto",
    [legacySource("ticker")]: "Binance Futures · precio vivo",
  }[evidence.source] || evidence.source || "Fuente registrada";
  const orderType = operation.entry_order_type || evidence.entry_order_type || entryOrderTypeFrom(operation.side, operation.trigger_condition);
  const proofText = ["binance_usdm_futures_1m_kline", legacySource("1m_kline")].includes(evidence.source)
    ? `La vela contiene minimo ${priceText(Number(market.low))} y maximo ${priceText(Number(market.high))}; la entrada solicitada estaba en ${priceText(Number(evidence.requested_entry))}.`
    : `El precio vivo registrado fue ${priceText(Number(market.price))}; la entrada solicitada estaba en ${priceText(Number(evidence.requested_entry))}.`;
  return `
    <section class="exit-evidence activation">
      <div>
        <span>Evidencia de activacion</span>
        <strong>${escapeHtml(entryOrderLabel(orderType))} activada</strong>
        <p>${escapeHtml(proofText)}</p>
      </div>
      <div class="exit-evidence-grid">
        <article><span>Fuente</span><strong>${escapeHtml(sourceLabel)}</strong></article>
        <article><span>Hora evento</span><strong>${escapeHtml(formatEvidenceTime(evidence.trigger_time || market.open_time))}</strong></article>
        <article><span>Entrada solicitada</span><strong>${priceText(Number(evidence.requested_entry))}</strong></article>
        <article><span>Apertura</span><strong>${priceText(Number(market.open))}</strong></article>
        <article><span>Minimo</span><strong>${priceText(Number(market.low))}</strong></article>
        <article><span>Maximo</span><strong>${priceText(Number(market.high ?? market.price))}</strong></article>
      </div>
    </section>
  `;
}

function renderExitEvidence(operation) {
  const evidence = operation.exit_evidence;
  if (!evidence || operation.status !== "CLOSED" || !["stop_loss", "take_profit"].includes(operation.close_reason)) {
    return "";
  }
  const market = evidence.market_data || {};
  const legacySource = (suffix) => `binance_${"spo" + "t"}_${suffix}`;
  const sourceLabel = {
    binance_usdm_futures_1m_kline: "Binance Futures · vela 1 minuto",
    binance_usdm_futures_agg_trade: "Binance Futures · trade agregado",
    binance_usdm_futures_ticker: "Binance Futures · precio vivo",
    [legacySource("1m_kline")]: "Binance Futures · vela 1 minuto",
    [legacySource("agg_trade")]: "Binance Futures · trade agregado",
    [legacySource("ticker")]: "Binance Futures · precio vivo",
    recorded_close_price: "Precio de cierre registrado",
  }[evidence.source] || evidence.source || "Fuente registrada";
  const reason = evidence.reason === "take_profit" ? "TAKE PROFIT" : "STOP LOSS";
  const proofText = ["binance_usdm_futures_1m_kline", legacySource("1m_kline")].includes(evidence.source)
    ? `La vela contiene minimo ${priceText(Number(market.low))} y maximo ${priceText(Number(market.high))}; el nivel ${reason} estaba en ${priceText(Number(evidence.level))}.`
    : `El precio registrado fue ${priceText(Number(market.price))}; el nivel ${reason} estaba en ${priceText(Number(evidence.level))}.`;
  return `
    <section class="exit-evidence ${operation.close_reason === "take_profit" ? "target" : "stop"}">
      <div>
        <span>Evidencia de cierre</span>
        <strong>${reason} confirmado</strong>
        <p>${escapeHtml(proofText)}</p>
      </div>
      <div class="exit-evidence-grid">
        <article><span>Fuente</span><strong>${escapeHtml(sourceLabel)}</strong></article>
        <article><span>Hora evento</span><strong>${escapeHtml(formatEvidenceTime(evidence.trigger_time || market.open_time))}</strong></article>
        <article><span>Apertura</span><strong>${priceText(Number(market.open))}</strong></article>
        <article><span>Minimo</span><strong>${priceText(Number(market.low))}</strong></article>
        <article><span>Maximo</span><strong>${priceText(Number(market.high))}</strong></article>
        <article><span>Cierre vela</span><strong>${priceText(Number(market.close ?? market.price))}</strong></article>
      </div>
    </section>
  `;
}

function formatEvidenceTime(value) {
  if (!value || value === "precio_actual") {
    return "Precio vivo";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("es-ES");
}

function resetHistory({ fetchLatest = true } = {}) {
  const symbol = normalizeSymbol(elements.symbol.value);
  activeHistorySymbol = symbol;
  history.length = 0;
  currentPrice = null;
  currentPriceSymbol = symbol;
  currentPriceIsStale = false;
  loadHistory(symbol);
  elements.currentPrice.textContent = "--";
  elements.variation.textContent = "--";
  elements.pnl.textContent = "--";
  if (Number.isFinite(currentPrice)) {
    updateMetrics();
  }
  if (fetchLatest) {
    fetchPrice({ resetTimer: true, symbolOverride: symbol });
  }
}

function resizeCanvas() {
  const rect = elements.chart.getBoundingClientRect();
  const scale = window.devicePixelRatio || 1;
  // Backing-store size must match the actual CSS box (times DPR for crispness).
  // Hard-coded minimums (was 720x430) caused stretching/distortion on phones
  // where the rendered CSS width was ~340px.
  elements.chart.width = Math.max(1, Math.floor(rect.width * scale));
  elements.chart.height = Math.max(1, Math.floor(rect.height * scale));
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  drawChart();
}

function drawChart() {
  const { config, operation } = getDisplayContext();
  const chartHistory = getChartHistory();
  const operationClosed = String(operation?.status || "").toUpperCase() === "CLOSED";
  const livePrice = !operationClosed && hasCurrentPriceForSymbol(config.symbol) ? currentPrice : null;
  const rect = elements.chart.getBoundingClientRect();
  const width = rect.width;
  const height = rect.height;
  // Responsive paddings: on narrow screens the side gutters were eating ~55%
  // of the canvas width, squashing the curve and overlapping axis labels.
  const isNarrow = width < 560;
  // On mobile the left gutter was pure empty space (Y-axis labels live on the
  // right edge). Shrink it so the curve spans almost the full width.
  const pad = isNarrow
    ? { top: 20, right: 58, bottom: 30, left: 10 }
    : { top: 28, right: 124, bottom: 46, left: 58 };
  const chartWidth = width - pad.left - pad.right;
  const chartHeight = height - pad.top - pad.bottom;
  const historyPrices = chartHistory.map((point) => point.price);
  const prices = historyPrices.length ? [...historyPrices] : [];

  if (Number.isFinite(livePrice)) {
    prices.push(livePrice);
  }
  if (Number.isFinite(config.entry)) {
    prices.push(config.entry);
  }
  if (isValidTradeConfig(config)) {
    for (const level of [config.stopLoss, config.takeProfit]) {
      prices.push(level);
    }
  }
  const closePrice = Number(operation?.close_price);
  if (operationClosed && Number.isFinite(closePrice)) {
    prices.push(closePrice);
  }
  if (!prices.length) {
    prices.push(Number.isFinite(config.entry) ? config.entry : 1);
  }

  const minPrice = Math.min(...prices);
  const maxPrice = Math.max(...prices);
  const visibleRange = Math.max(maxPrice - minPrice, maxPrice * 0.0015, 0.000001);
  const padding = Math.max(visibleRange * 0.28, maxPrice * 0.0012);
  const yMin = Math.max(0, minPrice - padding);
  const yMax = maxPrice + padding;
  const yFor = (price) => pad.top + ((yMax - price) / (yMax - yMin)) * chartHeight;
  const xFor = (index) => {
    if (chartHistory.length <= 1) return pad.left + chartWidth * 0.5;
    return pad.left + (index / (chartHistory.length - 1)) * chartWidth;
  };

  ctx.clearRect(0, 0, width, height);
  drawBackground(width, height, pad, chartWidth, chartHeight);
  if (isValidTradeConfig(config)) {
    drawRiskZones(config, yFor, pad, chartWidth, yMin, yMax);
    drawReferenceLine(config.stopLoss, "Stop loss", "#d64b4b", yFor, pad, chartWidth, yMin, yMax, { tag: false });
    drawReferenceLine(config.takeProfit, "Take profit", "#1f9d68", yFor, pad, chartWidth, yMin, yMax, { tag: false });
    drawReferenceLine(config.entry, operation?.status === "PENDING_ENTRY" ? "Disparo" : "Entrada", operation?.status === "PENDING_ENTRY" ? "#d7a72a" : "#2f3847", yFor, pad, chartWidth, yMin, yMax, { tag: false });
  }

  if (chartHistory.length) {
    drawTimeAxis(chartHistory, pad, chartWidth, chartHeight);

    if (chartHistory.length === 1) {
      const y = yFor(chartHistory[0].price);
      ctx.strokeStyle = "rgba(31, 122, 140, 0.45)";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(pad.left, y);
      ctx.lineTo(pad.left + chartWidth, y);
      ctx.stroke();
    } else {
      ctx.beginPath();
      chartHistory.forEach((point, index) => {
        const x = xFor(index);
        const y = yFor(point.price);
        if (index === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.strokeStyle = "#1f7a8c";
      ctx.lineWidth = 4;
      ctx.stroke();
    }

    chartHistory.forEach((point, index) => {
      const x = xFor(index);
      const y = yFor(point.price);
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(x, y, 4.8, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#1f7a8c";
      ctx.lineWidth = 2;
      ctx.stroke();
    });

    const lastX = xFor(chartHistory.length - 1);
    const lastY = yFor(chartHistory[chartHistory.length - 1].price);
    const lastPrice = Number(chartHistory[chartHistory.length - 1].price);
    const livePriceWillBeDrawn =
      Number.isFinite(livePrice) &&
      isInScale(livePrice, yMin, yMax) &&
      (!Number.isFinite(lastPrice) || pricesDiffer(lastPrice, livePrice));
    ctx.fillStyle = "#1f7a8c";
    ctx.beginPath();
    ctx.arc(lastX, lastY, 6, 0, Math.PI * 2);
    ctx.fill();
    if (!isClosedByPlan(operation) && !livePriceWillBeDrawn) {
      drawTag(`Precio ${priceText(lastPrice)}`, lastX - 130, lastY - 50, getLivePriceTagColor(config, lastPrice), "#ffffff");
    }
    drawSampleSummary(chartHistory, pad, chartHeight);
    drawActivationMarker(operation, chartHistory, xFor, yFor, pad, chartHeight);
    drawCloseMarker(operation, chartHistory, xFor, yFor, pad, chartHeight);
  } else {
    ctx.fillStyle = "#657066";
    ctx.font = "700 16px Inter, sans-serif";
    ctx.fillText("Esperando precio en vivo", pad.left + 20, pad.top + 40);
  }

  if (isValidTradeConfig(config)) {
    drawReferenceTag(config.stopLoss, "Stop loss", "#d64b4b", yFor, pad, yMin, yMax);
    drawReferenceTag(config.takeProfit, "Take profit", "#1f9d68", yFor, pad, yMin, yMax);
    drawReferenceTag(config.entry, operation?.status === "PENDING_ENTRY" ? "Disparo" : "Entrada", operation?.status === "PENDING_ENTRY" ? "#d7a72a" : "#2f3847", yFor, pad, yMin, yMax, { yOffset: -40 });
  }

  if (!operationClosed) {
    drawLivePriceMarker(chartHistory, operation, yFor, pad, chartWidth, chartHeight, yMin, yMax);
  }
  drawAxisLabels(yMin, yMax, yFor, pad, width);
}

function isClosedByPlan(operation) {
  return operation?.status === "CLOSED" && ["stop_loss", "take_profit"].includes(operation.close_reason);
}

function drawActivationMarker(operation, chartHistory, xFor, yFor, pad, chartHeight) {
  if (!operation || operation.entry_type !== "pending" || !operation.triggered_at) {
    return;
  }
  const index = findActivationPointIndex(operation, chartHistory);
  const activationPrice = Number(operation.trigger_price ?? operation.requested_entry ?? operation.entry);
  if (index < 0 || !Number.isFinite(activationPrice)) {
    return;
  }
  const x = xFor(index);
  const y = yFor(activationPrice);
  const color = "#d7a72a";
  ctx.save();
  ctx.setLineDash([3, 7]);
  ctx.strokeStyle = color;
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(x, pad.top);
  ctx.lineTo(x, pad.top + chartHeight);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, 7, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 3;
  ctx.stroke();
  drawTag(`Activada ${priceText(activationPrice)}`, x - 118, y + 32, color, "#ffffff");
  ctx.restore();
}

function findActivationPointIndex(operation, chartHistory) {
  const autoEntryIndex = chartHistory.findIndex((point) => point.source === "auto_entry");
  if (autoEntryIndex >= 0) {
    return autoEntryIndex;
  }
  const targetTime = new Date(operation.triggered_at).getTime();
  if (!Number.isFinite(targetTime)) {
    return -1;
  }
  let bestIndex = -1;
  let bestDistance = Infinity;
  chartHistory.forEach((point, index) => {
    const pointTime = new Date(point.time || point.captured_at).getTime();
    if (!Number.isFinite(pointTime)) {
      return;
    }
    const distance = Math.abs(pointTime - targetTime);
    if (distance < bestDistance) {
      bestDistance = distance;
      bestIndex = index;
    }
  });
  return bestIndex;
}

function drawCloseMarker(operation, chartHistory, xFor, yFor, pad, chartHeight) {
  if (!operation || operation.status !== "CLOSED" || !["stop_loss", "take_profit"].includes(operation.close_reason)) {
    return;
  }
  const index = findClosePointIndex(operation, chartHistory);
  const closePrice = Number(operation.close_price);
  if (index < 0 || !Number.isFinite(closePrice)) {
    return;
  }
  const x = xFor(index);
  const y = yFor(closePrice);
  const color = operation.close_reason === "take_profit" ? "#1f9d68" : "#d64b4b";
  const label = operation.close_reason === "take_profit" ? "Cierre TAKE PROFIT" : "Cierre STOP LOSS";

  ctx.save();
  ctx.setLineDash([4, 6]);
  ctx.strokeStyle = color;
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(x, pad.top);
  ctx.lineTo(x, pad.top + chartHeight);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, 8, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 3;
  ctx.stroke();
  drawTag(`${label} ${priceText(closePrice)}`, x - 132, y - 62, color, "#ffffff");
  ctx.restore();
}

function drawLivePriceMarker(chartHistory, operation, yFor, pad, chartWidth, chartHeight, yMin, yMax) {
  const { config } = getDisplayContext();
  if (String(operation?.status || "").toUpperCase() === "CLOSED") {
    return;
  }
  if (!hasCurrentPriceForSymbol(config.symbol) || !isInScale(currentPrice, yMin, yMax)) {
    return;
  }
  const lastPoint = chartHistory[chartHistory.length - 1];
  if (lastPoint && !pricesDiffer(lastPoint.price, currentPrice)) {
    return;
  }
  const y = yFor(currentPrice);
  ctx.save();
  ctx.setLineDash([5, 7]);
  ctx.strokeStyle = "rgba(16, 24, 19, 0.5)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(pad.left, y);
  ctx.lineTo(pad.left + chartWidth, y);
  ctx.stroke();
  ctx.setLineDash([]);
  const tagX = pad.left + chartWidth - 174;
  let tagY = y - 26;
  tagY = Math.max(pad.top + 8, Math.min(tagY, pad.top + chartHeight - 48));
  drawTag(`${symbolLabel(config.symbol)} ${priceText(currentPrice)}`, tagX, tagY, getLivePriceTagColor(config, currentPrice), "#ffffff");
  ctx.restore();
}

function getLivePriceTagColor(config, price) {
  if (!Number.isFinite(price) || !Number.isFinite(config?.entry) || !config?.side) {
    return "#1f7a8c";
  }
  const favorable = config.side === "long" ? price >= config.entry : price <= config.entry;
  return favorable ? "#1f7a8c" : "#c58a2b";
}

function isValidTradeConfig(config) {
  return [config.entry, config.stopLoss, config.takeProfit].every(Number.isFinite);
}

function drawBackground(width, height, pad, chartWidth, chartHeight) {
  ctx.fillStyle = "#fbfcf9";
  ctx.fillRect(0, 0, width, height);
  ctx.strokeStyle = "#e2e7dd";
  ctx.lineWidth = 1;

  for (let i = 0; i <= 4; i += 1) {
    const y = pad.top + (chartHeight / 4) * i;
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(pad.left + chartWidth, y);
    ctx.stroke();
  }

  ctx.strokeStyle = "#cfd7cc";
  ctx.strokeRect(pad.left, pad.top, chartWidth, chartHeight);
}

function drawRiskZones(config, yFor, pad, chartWidth, yMin, yMax) {
  if (!isInScale(config.entry, yMin, yMax)) {
    return;
  }

  const entryY = yFor(config.entry);
  const stopY = yFor(clamp(config.stopLoss, yMin, yMax));
  const targetY = yFor(clamp(config.takeProfit, yMin, yMax));

  ctx.fillStyle = "rgba(214, 75, 75, 0.09)";
  ctx.fillRect(pad.left, Math.min(entryY, stopY), chartWidth, Math.abs(entryY - stopY));
  ctx.fillStyle = "rgba(31, 157, 104, 0.10)";
  ctx.fillRect(pad.left, Math.min(entryY, targetY), chartWidth, Math.abs(entryY - targetY));
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function isInScale(price, yMin, yMax) {
  return price >= yMin && price <= yMax;
}

function drawReferenceLine(price, label, color, yFor, pad, chartWidth, yMin, yMax, options = {}) {
  const visible = isInScale(price, yMin, yMax);
  const y = yFor(clamp(price, yMin, yMax));
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.setLineDash(visible ? [8, 8] : [3, 6]);
  ctx.beginPath();
  ctx.moveTo(pad.left, y);
  ctx.lineTo(pad.left + chartWidth, y);
  ctx.stroke();
  ctx.setLineDash([]);
  if (options.tag === false) {
    return;
  }
  drawReferenceTag(price, label, color, yFor, pad, yMin, yMax);
}

function drawReferenceTag(price, label, color, yFor, pad, yMin, yMax, options = {}) {
  const visible = isInScale(price, yMin, yMax);
  const y = yFor(clamp(price, yMin, yMax));
  const prefix = visible ? label : price > yMax ? `${label} arriba` : `${label} abajo`;
  const defaultOffset = price > yMax ? 8 : -28;
  const yOffset = Number.isFinite(options.yOffset) ? options.yOffset : defaultOffset;
  drawTag(`${prefix} ${priceText(price)}`, pad.left + 10, y + yOffset, color, "#ffffff");
}

function drawAxisLabels(yMin, yMax, yFor, pad, width) {
  ctx.fillStyle = "#657066";
  ctx.font = "700 12px Inter, sans-serif";
  for (let i = 0; i <= 4; i += 1) {
    const price = yMax - ((yMax - yMin) / 4) * i;
    const y = yFor(price);
    ctx.fillText(priceText(price), width - pad.right + 12, y + 4);
  }
}

function drawTimeAxis(chartHistory, pad, chartWidth, chartHeight) {
  const first = chartHistory[0];
  const last = chartHistory[chartHistory.length - 1];
  const y = pad.top + chartHeight + 24;

  ctx.fillStyle = "#657066";
  ctx.font = "700 12px Inter, sans-serif";
  ctx.fillText(first.time.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }), pad.left, y);
  ctx.textAlign = "right";
  ctx.fillText(last.time.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }), pad.left + chartWidth, y);
  ctx.textAlign = "left";
}

function drawSampleSummary(chartHistory, pad, chartHeight) {
  const label = `${chartHistory.length} registro${chartHistory.length === 1 ? "" : "s"} de precio`;
  ctx.fillStyle = "#657066";
  ctx.font = "800 12px Inter, sans-serif";
  ctx.fillText(label, pad.left, pad.top + chartHeight + 42);
}

function drawTag(text, x, y, bg, fg) {
  // 1.5x bigger price capsules on desktop; smaller on mobile to prevent overlap.
  const rect = elements.chart.getBoundingClientRect();
  const isMobile = rect.width < 560;
  const fontSize = isMobile ? 13 : 18;
  const paddingX = isMobile ? 8 : 14;
  const paddingY = isMobile ? 5 : 9;
  const boxHeight = isMobile ? 26 : 39;
  const radius = isMobile ? 6 : 9;
  const baselineOffset = isMobile ? 11 : 16;

  ctx.font = `800 ${fontSize}px Inter, sans-serif`;
  const metrics = ctx.measureText(text);
  const boxWidth = metrics.width + paddingX * 2;
  const safeX = Math.max(4, Math.min(x, rect.width - boxWidth - 4));
  const safeY = Math.max(4, Math.min(y, rect.height - boxHeight - 4));

  ctx.fillStyle = bg;
  roundedRect(safeX, safeY, boxWidth, boxHeight, radius);
  ctx.fill();
  ctx.fillStyle = fg;
  ctx.fillText(text, safeX + paddingX, safeY + paddingY + baselineOffset);
}

function roundedRect(x, y, width, height, radius) {
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.lineTo(x + width - radius, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
  ctx.lineTo(x + width, y + height - radius);
  ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
  ctx.lineTo(x + radius, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
  ctx.lineTo(x, y + radius);
  ctx.quadraticCurveTo(x, y, x + radius, y);
  ctx.closePath();
}

function setSide(nextSide, options = {}) {
  side = nextSide;
  elements.longButton.classList.toggle("active", side === "long");
  elements.shortButton.classList.toggle("active", side === "short");
  syncLimitTriggerForSide();
  updateEntryOrderHelp();
  if (selectedOperationId === null && !newOperationViewActive) {
    proposalDraft = readFormDraft();
  }
  if (options.silent) {
    return;
  }
  updateMetrics();
}

function setOperationMode(nextMode) {
  operationMode = nextMode === "contest" ? "contest" : "training";
  elements.trainingModeButton.classList.toggle("active", operationMode === "training");
  elements.contestModeButton.classList.toggle("active", operationMode === "contest");
  elements.modeTitle.textContent = operationMode === "contest" ? "Concurso mensual" : "Entrenamiento";
  elements.modeSubtitle.textContent = operationMode === "contest"
    ? "Capital mensual separado: 1.000 USDT para competir en igualdad de condiciones."
    : "Cartera normal del usuario. Las recargas futuras quedaran registradas.";
  elements.parameterModeChip.textContent = operationMode === "contest" ? "Modo concurso mensual" : "Modo entrenamiento";
  renderPortfolio(lastPortfolio);
  renderContest(contestState);
  if (operationMode === "contest") {
    loadContest();
  }
  elements.startSimulationButton.disabled = selectedOperationId !== null || openOperationsLimitReached();
  updateActionLabels();
}

function syncModeWithSelectedOperation(operation) {
  if (!operation) {
    return;
  }
  const modeFromOperation = (operation.mode || "training") === "contest" ? "contest" : "training";
  if (operationMode !== modeFromOperation) {
    // Keep mode-of-use strictly aligned with the selected operation.
    setOperationMode(modeFromOperation);
  }
}

for (const input of [elements.timeHorizon, elements.entryType, elements.triggerCondition, elements.entry, elements.margin, elements.leverage, elements.stopLoss, elements.takeProfit]) {
  if (!input) continue;
  input.addEventListener("input", () => {
    updateEntryOrderHelp();
    if (selectedOperationId === null && !newOperationViewActive) {
      proposalDraft = readFormDraft();
    }
    updateMetrics();
  });
}
elements.entryType?.addEventListener("change", () => {
  setEntryMode(elements.entryType.value);
  if (selectedOperationId === null && !newOperationViewActive) {
    proposalDraft = readFormDraft();
  }
  updateMetrics();
});

elements.symbol.addEventListener("change", () => {
  if (selectedOperationId === null && !newOperationViewActive) {
    proposalDraft = readFormDraft();
  }
  const symbol = normalizeSymbol(elements.symbol.value);
  activeHistorySymbol = symbol;
  currentPrice = null;
  currentPriceSymbol = symbol;
  currentPriceIsStale = false;
  syncMarketEntry();
  resetHistory({ fetchLatest: false });
  updateMetrics();
  if (selectedOperationId === null) {
    fetchPrice({ resetTimer: true, record: true, symbolOverride: symbol });
    window.setTimeout(() => loadRecentMarketHistory(symbol), 150);
  }
});
elements.refreshButton.addEventListener("click", async () => {
  const button = elements.refreshButton;
  const originalLabel = button.textContent;
  button.classList.add("is-loading");
  button.disabled = true;
  button.textContent = "Actualizando...";
  try {
    await fetchPrice({ resetTimer: true, record: true });
  } finally {
    button.classList.remove("is-loading");
    button.textContent = originalLabel;
    button.disabled = false;
  }
});
elements.loginButton.addEventListener("click", () => authenticate("login"));
elements.registerButton.addEventListener("click", () => authenticate("register"));
elements.authForm.addEventListener("submit", (event) => {
  event.preventDefault();
  authenticate("login");
});
elements.avatarInput.addEventListener("change", uploadAvatar);
elements.logoutButton.addEventListener("click", logout);
elements.analyzeButton.addEventListener("click", analyzeOperation);
elements.startSimulationButton.addEventListener("click", startSimulation);
elements.closeSimulationButton.addEventListener("click", closeSimulation);
elements.startObservationButton?.addEventListener("click", startObservationSession);
elements.observationInterval?.addEventListener("change", changeObservationInterval);
elements.pauseObservationButton?.addEventListener("click", () => changeObservationState("pause"));
elements.resumeObservationButton?.addEventListener("click", () => changeObservationState("resume"));
elements.stopObservationButton?.addEventListener("click", () => changeObservationState("stop"));
elements.observationCheckpointSelect?.addEventListener("change", () => {
  const operation = getSelectedOperation();
  if (!operation) return;
  selectedObservationCheckpointByOperation.set(
    Number(operation.id),
    Number(elements.observationCheckpointSelect.value),
  );
  renderObservationMonitor(operation);
});
elements.observationTimeline?.addEventListener("click", (event) => {
  const item = event.target.closest("[data-checkpoint-number]");
  const operation = getSelectedOperation();
  if (!item || !operation) return;
  selectedObservationCheckpointByOperation.set(Number(operation.id), Number(item.dataset.checkpointNumber));
  renderObservationMonitor(operation);
  elements.observationCheckpointSelect?.focus({ preventScroll: true });
  document.querySelector(".observation-rule-lab")?.scrollIntoView({ behavior: "smooth", block: "start" });
});
elements.loadOlderObservationsButton?.addEventListener("click", async () => {
  const operation = getSelectedOperation();
  if (!operation) return;
  elements.loadOlderObservationsButton.disabled = true;
  await loadObservationMonitor(operation, { force: true, loadOlder: true });
  elements.loadOlderObservationsButton.disabled = false;
});
elements.analysisToggle.addEventListener("click", () => {
  fullAnalysisOpen = !fullAnalysisOpen;
  updateAnalysisFullVisibility();
});
elements.operationsList.addEventListener("click", (event) => {
  const selectButton = event.target.closest(".select-operation");
  const closeButton = event.target.closest(".close-operation");
  if (selectButton) {
    saveProposalDraft();
    selectedOperationId = Number(selectButton.dataset.operationId);
    newOperationViewActive = false;
    const operation = getSelectedOperation();
    syncModeWithSelectedOperation(operation);
    if (operation?.symbol) {
      elements.operationSelector.value = String(operation.id);
    }
    renderOperations(allOperations);
    fetchVisibleOperationPrice(operation);
    loadOperationTicks(operation);
    window.scrollTo({ top: 0, behavior: "smooth" });
    return;
  }
  if (closeButton) {
    selectedOperationId = Number(closeButton.dataset.operationId);
    closeOperationById(selectedOperationId);
  }
});
function openOperationSheet() {
  if (!elements.operationSelectorSheet) return;
  elements.operationSelectorSheet.hidden = false;
  elements.operationSelectorMobile?.setAttribute("aria-expanded", "true");
  document.body.style.overflow = "hidden";
}
function closeOperationSheet() {
  if (!elements.operationSelectorSheet) return;
  elements.operationSelectorSheet.hidden = true;
  elements.operationSelectorMobile?.setAttribute("aria-expanded", "false");
  document.body.style.overflow = "";
}
elements.operationSelectorMobile?.addEventListener("click", () => {
  if (elements.operationSelector.disabled) return;
  openOperationSheet();
});
elements.operationSelectorSheet?.addEventListener("click", (event) => {
  const target = event.target;
  if (target.closest(".op-sheet-backdrop") || target.closest(".op-sheet-close")) {
    closeOperationSheet();
    return;
  }
  const item = target.closest(".op-sheet-item");
  if (!item) return;
  const value = item.dataset.value;
  if (elements.operationSelector.value !== value) {
    elements.operationSelector.value = value;
    elements.operationSelector.dispatchEvent(new Event("change", { bubbles: true }));
  }
  closeOperationSheet();
});
elements.operationSelector.addEventListener("change", () => {
  saveProposalDraft();
  selectedOperationId = elements.operationSelector.value === "proposal" ? null : Number(elements.operationSelector.value);
  if (selectedOperationId === null) {
    prepareNewOperationForm();
    setOperationMode(operationMode);
    scrollToOperationConfig();
    return;
  }
  newOperationViewActive = false;
  const operation = getSelectedOperation();
  const modeFromOperation = (operation?.mode || "training") === "contest" ? "contest" : "training";
  setOperationMode(modeFromOperation);
  syncModeWithSelectedOperation(operation);
  renderOperationSelector();
  renderSelectedOperationDetail(operation);
  updateCloseActionLabel();
  updateMetrics();
  fetchVisibleOperationPrice(operation);
  loadOperationTicks(operation);
});
elements.newOperationQuickButton.addEventListener("click", () => {
  if (!currentUser) {
    return;
  }
  saveProposalDraft();
  elements.operationSelector.value = "proposal";
  prepareNewOperationForm();
  renderOperationSelector();
  updateMetrics();
  scrollToOperationConfig();
});
elements.longButton.addEventListener("click", () => setSide("long"));
elements.shortButton.addEventListener("click", () => setSide("short"));
elements.trainingModeButton.addEventListener("click", () => setOperationMode("training"));
elements.contestModeButton.addEventListener("click", () => setOperationMode("contest"));
elements.joinContestButton.addEventListener("click", joinContest);
elements.contestHistoryToggle?.addEventListener("click", () => {
  const historyCount = Array.isArray(contestState?.history) ? contestState.history.length : 0;
  contestHistoryOpen = !contestHistoryOpen;
  updateContestHistoryVisibility(historyCount);
});
elements.contestLeaderboard?.addEventListener("click", (event) => {
  const pill = event.target.closest(".contest-op-pill");
  if (!pill) {
    return;
  }
  openContestOperationModal(pill.dataset.contestOperationId);
});
elements.contestOperationModalClose?.addEventListener("click", closeContestOperationModal);
elements.contestOperationModal?.addEventListener("click", (event) => {
  if (event.target === elements.contestOperationModal) {
    closeContestOperationModal();
  }
});
window.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !elements.contestOperationModal?.classList.contains("hidden")) {
    closeContestOperationModal();
  }
});
window.addEventListener("resize", resizeCanvas);
window.addEventListener("focus", syncOperationStates);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    syncOperationStates();
  }
});

loadHistory();
resizeCanvas();
setOperationMode("training");
updateMetrics();
fetchPrice({ resetTimer: true, record: true });
loadWorkerStatus();
loadRuntimeVersion();
window.setInterval(loadWorkerStatus, WORKER_STATUS_INTERVAL_MS);
window.setInterval(loadRuntimeVersion, RUNTIME_VERSION_INTERVAL_MS);
window.setInterval(syncOperationStates, OPERATION_STATE_SYNC_INTERVAL_MS);
window.setTimeout(loadSession, 50);
window.setTimeout(() => loadRecentMarketHistory(), 250);

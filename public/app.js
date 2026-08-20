// Graph Database Benchmarking Dashboard Controller

const PALETTE = {
  cognodb: '#6366f1',   // Indigo
  neo4j: '#0ea5e9',     // Sky Blue
  memgraph: '#10b981',  // Emerald
  falkordb: '#f59e0b',  // Amber
  arangodb: '#ec4899',  // Pink
};

const DISPLAY_NAMES = {
  cognodb: 'CognoDB Cloud',
  neo4j: 'Neo4j AuraDB',
  memgraph: 'Memgraph Cloud',
  falkordb: 'FalkorDB Cloud',
  arangodb: 'ArangoDB Oasis',
};

const SPECS_INFO = {
  cognodb: {
    tier: 'Free Tier (c0)',
    specs: 'Burstable 0.5 vCPU, 256 MB RAM, 1 GB Disk',
    lang: 'OpenCypher',
    driver: 'neo4j-python (Bolt+s)',
    transport: 'TLS TCP Bolt'
  },
  neo4j: {
    tier: 'AuraDB Free',
    specs: '1 vCPU, 1 GB RAM, 1 GB Disk (max 200k/400k)',
    lang: 'Cypher',
    driver: 'neo4j-python (neo4j+s)',
    transport: 'TLS TCP Bolt'
  },
  memgraph: {
    tier: 'Cloud Free Tier',
    specs: '1 vCPU, 1 GB RAM (In-Memory C++)',
    lang: 'OpenCypher',
    driver: 'neo4j-python (bolt+ssc)',
    transport: 'TLS TCP Bolt'
  },
  falkordb: {
    tier: 'Serverless Free Tier',
    specs: '1 vCPU, 1 GB RAM (GraphBLAS Sparse Matrices)',
    lang: 'OpenCypher',
    driver: 'falkordb-python (Redis Protocol)',
    transport: 'TLS Redis Protocol'
  },
  arangodb: {
    tier: 'ArangoGraph Oasis Free',
    specs: '1 vCPU, 1 GB RAM, 5 GB Disk',
    lang: 'AQL',
    driver: 'python-arango (HTTP/REST)',
    transport: 'HTTPS TLS REST'
  }
};

let benchmarkData = null;
let activePlatforms = ['cognodb', 'neo4j', 'memgraph', 'falkordb', 'arangodb'];
let selectedPercentile = 'p50_ms';
let charts = {};

// Chart.js default style configuration
Chart.defaults.color = '#94a3b8';
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.borderColor = 'rgba(255, 255, 255, 0.08)';

document.addEventListener('DOMContentLoaded', async () => {
  setupEventListeners();
  await loadBenchmarkData();
});

// Load Benchmark Data
async function loadBenchmarkData() {
  const possibleEndpoints = [
    '/api/results',
    'results/raw/benchmark_results.json',
    '/results/raw/benchmark_results.json'
  ];

  for (const url of possibleEndpoints) {
    try {
      const res = await fetch(url);
      if (res.ok) {
        benchmarkData = await res.json();
        if (benchmarkData && Object.keys(benchmarkData).length > 0) {
          break;
        }
      }
    } catch (e) {
      console.warn(`Failed to fetch from ${url}:`, e);
    }
  }

  if (!benchmarkData) {
    console.error("Unable to load benchmark results from any source.");
    return;
  }

  // Populate UI
  initPlatformFilters();
  renderSummaryTable();
  renderSpecsTable();
  renderPlatformsSummaryList();
  renderAllCharts();
  loadApiExplorer('/api/results');
}

// Setup Event Listeners
function setupEventListeners() {
  // Tabs Switching
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const tabId = btn.getAttribute('data-tab');
      switchTab(tabId);
    });
  });

  // Percentile Toggles
  document.querySelectorAll('#percentile-toggles .btn-toggle').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#percentile-toggles .btn-toggle').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      selectedPercentile = btn.getAttribute('data-metric');
      updateAllCharts();
    });
  });

  // Export JSON
  document.getElementById('btn-export-json').addEventListener('click', () => {
    if (!benchmarkData) return;
    const blob = new Blob([JSON.stringify(benchmarkData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'graphdb_benchmark_results.json';
    a.click();
    URL.revokeObjectURL(url);
  });

  // API Explorer Fetch
  document.getElementById('btn-fetch-api').addEventListener('click', () => {
    const endpoint = document.getElementById('api-endpoint-select').value;
    loadApiExplorer(endpoint);
  });

  // API Copy JSON
  document.getElementById('btn-copy-api').addEventListener('click', () => {
    const code = document.getElementById('api-response-code').innerText;
    navigator.clipboard.writeText(code).then(() => {
      const btn = document.getElementById('btn-copy-api');
      btn.innerText = 'Copied!';
      setTimeout(() => { btn.innerText = 'Copy JSON'; }, 1500);
    });
  });
}

// Switch Tab
function switchTab(tabId) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));

  const activeBtn = document.querySelector(`.tab-btn[data-tab="${tabId}"]`);
  const activePane = document.getElementById(`tab-${tabId}`);
  if (activeBtn) activeBtn.classList.add('active');
  if (activePane) activePane.classList.add('active');

  // Trigger chart resize if charts are rendered in hidden pane
  setTimeout(() => {
    Object.values(charts).forEach(c => c && c.resize());
  }, 100);
}

// Initialize Platform Filter Chips
function initPlatformFilters() {
  const container = document.getElementById('platform-toggles');
  container.innerHTML = '';

  const platforms = Object.keys(benchmarkData);
  platforms.forEach(p => {
    const chip = document.createElement('div');
    chip.className = 'platform-chip active';
    chip.setAttribute('data-platform', p);
    chip.innerHTML = `
      <span class="platform-color-dot" style="background: ${PALETTE[p] || '#64748b'}; box-shadow: 0 0 6px ${PALETTE[p] || '#64748b'}"></span>
      ${DISPLAY_NAMES[p] || p}
    `;

    chip.addEventListener('click', () => {
      if (activePlatforms.includes(p)) {
        if (activePlatforms.length > 1) {
          activePlatforms = activePlatforms.filter(item => item !== p);
          chip.classList.remove('active');
        }
      } else {
        activePlatforms.push(p);
        chip.classList.add('active');
      }
      updateAllCharts();
      renderSummaryTable();
    });

    container.appendChild(chip);
  });
}

// Render Summary Table
function renderSummaryTable() {
  const tbody = document.getElementById('summary-table-body');
  tbody.innerHTML = '';

  activePlatforms.forEach(p => {
    const data = benchmarkData[p];
    if (!data) return;

    const nodeRate = (data.ingest?.nodes_per_sec || 0).toLocaleString(undefined, { maximumFractionDigits: 0 });
    const edgeRate = (data.ingest?.edges_per_sec || 0).toLocaleString(undefined, { maximumFractionDigits: 0 });
    const wallClock = `${(data.ingest?.total_wall_clock_load_time_sec || 0).toFixed(1)}s`;
    const hop1 = `${(data.traversals?.hops?.['1_hop']?.p50_ms || 0).toFixed(1)} ms`;
    const hop3 = `${(data.traversals?.hops?.['3_hop']?.p50_ms || 0).toFixed(1)} ms`;
    const qps40 = `${(data.mixed_workload?.sweeps?.['40_clients']?.qps || 0).toFixed(1)} QPS`;

    let standingBadge = '<span class="badge" style="background: rgba(99, 102, 241, 0.2); color: #a5b4fc;">Competitive</span>';
    if (p === 'falkordb') standingBadge = '<span class="badge" style="background: rgba(245, 158, 11, 0.2); color: #fbbf24;">Ingest & QPS Leader</span>';
    if (p === 'memgraph') standingBadge = '<span class="badge" style="background: rgba(16, 185, 129, 0.2); color: #34d399;">Fastest Edge Load</span>';
    if (p === 'cognodb') standingBadge = '<span class="badge" style="background: rgba(99, 102, 241, 0.3); color: #c7d2fe;">0.5 vCPU / 256MB Parity</span>';

    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>
        <div style="display: flex; align-items: center; gap: 0.5rem; font-weight: 600;">
          <span style="width: 8px; height: 8px; border-radius: 50%; background: ${PALETTE[p] || '#fff'};"></span>
          ${DISPLAY_NAMES[p] || p}
        </div>
      </td>
      <td><strong>${nodeRate}</strong> n/s</td>
      <td><strong>${edgeRate}</strong> e/s</td>
      <td>${wallClock}</td>
      <td>${hop1}</td>
      <td>${hop3}</td>
      <td><strong>${qps40}</strong></td>
      <td>${standingBadge}</td>
    `;
    tbody.appendChild(tr);
  });
}

// Render Specs Table
function renderSpecsTable() {
  const tbody = document.getElementById('specs-table-body');
  tbody.innerHTML = '';

  Object.keys(DISPLAY_NAMES).forEach(p => {
    const spec = SPECS_INFO[p] || {};
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>
        <div style="display: flex; align-items: center; gap: 0.5rem; font-weight: 600;">
          <span style="width: 8px; height: 8px; border-radius: 50%; background: ${PALETTE[p] || '#fff'};"></span>
          ${DISPLAY_NAMES[p] || p}
        </div>
      </td>
      <td><span class="badge badge-accent">${spec.tier || 'N/A'}</span></td>
      <td><code>${spec.specs || 'N/A'}</code></td>
      <td>${spec.lang || 'Cypher'}</td>
      <td><code>${spec.driver || 'N/A'}</code></td>
      <td>${spec.transport || 'TLS'}</td>
    `;
    tbody.appendChild(tr);
  });
}

// Render Platform Summary List in Overview
function renderPlatformsSummaryList() {
  const container = document.getElementById('platforms-summary-list');
  container.innerHTML = '';

  Object.keys(DISPLAY_NAMES).forEach(p => {
    const spec = SPECS_INFO[p] || {};
    const div = document.createElement('div');
    div.className = 'platform-item';
    div.innerHTML = `
      <div class="platform-item-title">
        <span style="width: 10px; height: 10px; border-radius: 50%; background: ${PALETTE[p]}; box-shadow: 0 0 8px ${PALETTE[p]};"></span>
        ${DISPLAY_NAMES[p]}
      </div>
      <div class="platform-item-spec">${spec.specs}</div>
    `;
    container.appendChild(div);
  });
}

// Render All Charts
function renderAllCharts() {
  renderIngestThroughputChart();
  renderIngestWalltimeChart();
  renderTraversalsChart();
  renderHopDegradationChart();
  renderLookupsChart();
  renderAggregationsChart();
  renderConcurrencyQpsChart();
  renderConcurrencyLatencyChart();
}

function updateAllCharts() {
  renderAllCharts();
}

// 1. Ingest Throughput Chart
function renderIngestThroughputChart() {
  const ctx = document.getElementById('chart-ingest-throughput');
  if (!ctx) return;
  if (charts['ingest-throughput']) charts['ingest-throughput'].destroy();

  const labels = activePlatforms.map(p => DISPLAY_NAMES[p]);
  const nodeData = activePlatforms.map(p => benchmarkData[p]?.ingest?.nodes_per_sec || 0);
  const edgeData = activePlatforms.map(p => benchmarkData[p]?.ingest?.edges_per_sec || 0);

  charts['ingest-throughput'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Nodes Ingestion (nodes/sec)',
          data: nodeData,
          backgroundColor: activePlatforms.map(p => PALETTE[p] || '#6366f1'),
          borderRadius: 6,
        },
        {
          label: 'Edges Ingestion (relationships/sec)',
          data: edgeData,
          backgroundColor: activePlatforms.map(p => (PALETTE[p] || '#06b6d4') + '99'),
          borderRadius: 6,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'top' },
        tooltip: {
          callbacks: {
            label: (item) => `${item.dataset.label}: ${item.parsed.y.toLocaleString()} ops/s`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Throughput (Records / Sec)' }
        }
      }
    }
  });
}

// 2. Ingest Wall-Time Chart
function renderIngestWalltimeChart() {
  const ctx = document.getElementById('chart-ingest-walltime');
  if (!ctx) return;
  if (charts['ingest-walltime']) charts['ingest-walltime'].destroy();

  const labels = activePlatforms.map(p => DISPLAY_NAMES[p]);
  const wallTimes = activePlatforms.map(p => benchmarkData[p]?.ingest?.total_wall_clock_load_time_sec || 0);

  charts['ingest-walltime'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Total Wall-Clock Time (s)',
        data: wallTimes,
        backgroundColor: activePlatforms.map(p => PALETTE[p] || '#6366f1'),
        borderRadius: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => `Total Load Time: ${item.parsed.y.toFixed(1)} seconds`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Seconds (Lower is Better)' }
        }
      }
    }
  });
}

// 3. Multi-Hop Traversals Chart
function renderTraversalsChart() {
  const ctx = document.getElementById('chart-traversals');
  if (!ctx) return;
  if (charts['traversals']) charts['traversals'].destroy();

  const labels = activePlatforms.map(p => DISPLAY_NAMES[p]);
  const hop1 = activePlatforms.map(p => benchmarkData[p]?.traversals?.hops?.['1_hop']?.[selectedPercentile] || 0);
  const hop2 = activePlatforms.map(p => benchmarkData[p]?.traversals?.hops?.['2_hop']?.[selectedPercentile] || 0);
  const hop3 = activePlatforms.map(p => benchmarkData[p]?.traversals?.hops?.['3_hop']?.[selectedPercentile] || 0);

  charts['traversals'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: `1-Hop (${selectedPercentile.replace('_ms', '')})`,
          data: hop1,
          backgroundColor: '#38bdf8',
          borderRadius: 4,
        },
        {
          label: `2-Hop (${selectedPercentile.replace('_ms', '')})`,
          data: hop2,
          backgroundColor: '#818cf8',
          borderRadius: 4,
        },
        {
          label: `3-Hop (${selectedPercentile.replace('_ms', '')})`,
          data: hop3,
          backgroundColor: '#c084fc',
          borderRadius: 4,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'top' },
        tooltip: {
          callbacks: {
            label: (item) => `${item.dataset.label}: ${item.parsed.y.toFixed(2)} ms`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Latency (ms)' }
        }
      }
    }
  });
}

// 4. Hop Degradation Chart
function renderHopDegradationChart() {
  const ctx = document.getElementById('chart-hop-degradation');
  if (!ctx) return;
  if (charts['hop-degradation']) charts['hop-degradation'].destroy();

  const labels = activePlatforms.map(p => DISPLAY_NAMES[p]);
  const degradation = activePlatforms.map(p => {
    const h1 = benchmarkData[p]?.traversals?.hops?.['1_hop']?.p50_ms || 1;
    const h3 = benchmarkData[p]?.traversals?.hops?.['3_hop']?.p50_ms || 1;
    return (((h3 - h1) / h1) * 100).toFixed(1);
  });

  charts['hop-degradation'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: '% Latency Increase (1-Hop to 3-Hop)',
        data: degradation,
        backgroundColor: activePlatforms.map(p => PALETTE[p] || '#6366f1'),
        borderRadius: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => `Hop Degradation: +${item.parsed.y}%`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: '% Increase' }
        }
      }
    }
  });
}

// 5. Lookups Chart
function renderLookupsChart() {
  const ctx = document.getElementById('chart-lookups');
  if (!ctx) return;
  if (charts['lookups']) charts['lookups'].destroy();

  const labels = activePlatforms.map(p => DISPLAY_NAMES[p]);
  const pointLookups = activePlatforms.map(p => benchmarkData[p]?.lookups?.point_lookup?.[selectedPercentile] || 0);
  const filteredLookups = activePlatforms.map(p => benchmarkData[p]?.lookups?.filtered_lookup?.[selectedPercentile] || 0);

  charts['lookups'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Indexed Point Lookup (id)',
          data: pointLookups,
          backgroundColor: '#34d399',
          borderRadius: 4,
        },
        {
          label: 'Filtered Property Scan',
          data: filteredLookups,
          backgroundColor: '#fbbf24',
          borderRadius: 4,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Latency (ms)' }
        }
      }
    }
  });
}

// 6. Aggregations Chart
function renderAggregationsChart() {
  const ctx = document.getElementById('chart-aggregations');
  if (!ctx) return;
  if (charts['aggregations']) charts['aggregations'].destroy();

  const labels = activePlatforms.map(p => DISPLAY_NAMES[p]);
  const aggLatencies = activePlatforms.map(p => benchmarkData[p]?.aggregations?.[selectedPercentile] || 0);

  charts['aggregations'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Group-By Developer Category Latency (ms)',
        data: aggLatencies,
        backgroundColor: activePlatforms.map(p => PALETTE[p] || '#6366f1'),
        borderRadius: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Latency (ms)' }
        }
      }
    }
  });
}

// 7. Concurrency QPS Chart
function renderConcurrencyQpsChart() {
  const ctx = document.getElementById('chart-concurrency-qps');
  if (!ctx) return;
  if (charts['concurrency-qps']) charts['concurrency-qps'].destroy();

  const clientLevels = ['1_clients', '10_clients', '20_clients', '40_clients'];
  const xLabels = ['1 Client', '10 Clients', '20 Clients', '40 Clients'];

  const datasets = activePlatforms.map(p => {
    const qpsValues = clientLevels.map(c => benchmarkData[p]?.mixed_workload?.sweeps?.[c]?.qps || 0);
    return {
      label: DISPLAY_NAMES[p],
      data: qpsValues,
      borderColor: PALETTE[p],
      backgroundColor: PALETTE[p] + '33',
      tension: 0.3,
      fill: false,
      borderWidth: 3,
      pointRadius: 5,
      pointHoverRadius: 7,
    };
  });

  charts['concurrency-qps'] = new Chart(ctx, {
    type: 'line',
    data: {
      labels: xLabels,
      datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'top' },
        tooltip: {
          callbacks: {
            label: (item) => `${item.dataset.label}: ${item.parsed.y.toFixed(1)} QPS`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Throughput (Queries / Sec)' }
        }
      }
    }
  });
}

// 8. Concurrency Latency Chart
function renderConcurrencyLatencyChart() {
  const ctx = document.getElementById('chart-concurrency-latency');
  if (!ctx) return;
  if (charts['concurrency-latency']) charts['concurrency-latency'].destroy();

  const clientLevels = ['1_clients', '10_clients', '20_clients', '40_clients'];
  const xLabels = ['1 Client', '10 Clients', '20 Clients', '40 Clients'];

  const datasets = activePlatforms.map(p => {
    const latValues = clientLevels.map(c => benchmarkData[p]?.mixed_workload?.sweeps?.[c]?.p95_ms || 0);
    return {
      label: DISPLAY_NAMES[p],
      data: latValues,
      borderColor: PALETTE[p],
      backgroundColor: PALETTE[p] + '33',
      tension: 0.3,
      fill: false,
      borderWidth: 3,
      pointRadius: 5,
    };
  });

  charts['concurrency-latency'] = new Chart(ctx, {
    type: 'line',
    data: {
      labels: xLabels,
      datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'top' },
        tooltip: {
          callbacks: {
            label: (item) => `${item.dataset.label}: ${item.parsed.y.toFixed(1)} ms (p95)`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'p95 Tail Latency (ms)' }
        }
      }
    }
  });
}

// API Explorer Fetch Handler
async function loadApiExplorer(endpoint) {
  const codeElem = document.getElementById('api-response-code');
  const statusElem = document.getElementById('api-status-code');
  codeElem.innerText = 'Fetching endpoint...';

  try {
    const res = await fetch(endpoint);
    statusElem.innerText = `${res.status} ${res.statusText}`;
    const data = await res.json();
    codeElem.innerText = JSON.stringify(data, null, 2);
  } catch (err) {
    statusElem.innerText = 'Error / Local Fallback';
    if (benchmarkData) {
      codeElem.innerText = JSON.stringify(benchmarkData, null, 2);
    } else {
      codeElem.innerText = JSON.stringify({ error: err.message }, null, 2);
    }
  }
}

// Modal functions
function openModal(imgSrc, title) {
  document.getElementById('modal-img').src = imgSrc;
  document.getElementById('modal-title').innerText = title;
  document.getElementById('image-modal').classList.add('active');
}

function closeModal() {
  document.getElementById('image-modal').classList.remove('active');
}
window.onclick = function(e) {
  const modal = document.getElementById('image-modal');
  if (e.target === modal) {
    closeModal();
  }
};

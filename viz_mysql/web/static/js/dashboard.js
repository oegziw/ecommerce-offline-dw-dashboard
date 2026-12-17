/* 电商离线数仓经营看板 —— 数据全部来自 window.DASHBOARD_DATA（由 MySQL 结果库导出） */
(function () {
  'use strict';

  const DATA = window.DASHBOARD_DATA;
  if (!DATA || !DATA.tables) {
    document.body.innerHTML = '<div style="padding:60px;color:#e9f3ff;font-family:Microsoft YaHei;">' +
      '<h2>未找到看板数据</h2><p>请先运行 viz_mysql/scripts/export_dashboard_data.py 生成 static/data/dashboard_data.js。</p></div>';
    return;
  }

  const T = DATA.tables;
  const FONT = '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Segoe UI", Arial, sans-serif';
  const N = (v) => Number(v);
  const R = (v, d = 2) => Number(v).toFixed(d);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[ch]));
  const fmtInt = (v) => Math.round(N(v)).toLocaleString('en-US');
  const fmtMoney = (v) => '¥' + N(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const fmtPct = (v, d = 2) => (N(v) * 100).toFixed(d) + '%';
  const fmtPctNum = (v, d = 1) => N(v).toFixed(d) + '%';
  const fmtYi = (v) => (N(v) / 1e8).toFixed(2) + ' 亿元';
  const fmtWan = (v, d = 1) => (N(v) / 1e4).toLocaleString('en-US', { maximumFractionDigits: d }) + ' 万';
  const fmtAxisMoney = (v) => {
    const n = N(v);
    if (Math.abs(n) >= 1e8) return (n / 1e8).toFixed(1) + '亿';
    if (Math.abs(n) >= 1e4) return (n / 1e4).toFixed(0) + '万';
    return String(n);
  };
  const fmtAxisQty = (v) => {
    const n = N(v);
    if (Math.abs(n) >= 1e4) return (n / 1e4).toFixed(0) + '万';
    return fmtInt(n);
  };

  const C = {
    cyan: '#37d6ff', teal: '#32e0b3', gold: '#ffc857', pink: '#ff8fc8',
    purple: '#a691ff', blue: '#5b8cff', coral: '#ff7d7d', muted: '#8ea9c9', faint: '#627d9c'
  };
  const TIER_COLORS = { '高活跃': '#37d6ff', '中活跃': '#5b8cff', '低活跃': '#a691ff', '沉睡': '#60748f' };
  const CATEGORY_COLORS = {
    '3C电子': '#4da3ff', '美妆护肤': '#ff8fc8', '服装鞋帽': '#ffc857', '家居日用': '#32e0b3', '食品生鲜': '#ff9b6a'
  };
  const SEGMENT_COLORS = {
    '重要价值客户': '#ffc857', '重要发展客户': '#37d6ff', '重要保持客户': '#32e0b3', '重要挽留客户': '#a691ff',
    '一般价值客户': '#5b8cff', '一般发展客户': '#7bd1ff', '一般保持客户': '#7ee6c8', '一般挽留客户': '#8296b0'
  };
  const CHANNEL_COLORS = ['#37d6ff', '#5b8cff', '#32e0b3', '#ffc857', '#a691ff'];

  const AXIS = {
    axisLine: { lineStyle: { color: 'rgba(126,168,212,.22)' } },
    axisTick: { show: false },
    axisLabel: { color: '#879fbd', fontSize: 11, fontFamily: FONT, margin: 10 },
    splitLine: { lineStyle: { color: 'rgba(126,168,212,.08)' } },
    splitArea: { show: false }
  };
  const TOOLTIP = {
    trigger: 'axis',
    confine: true,
    backgroundColor: 'rgba(7,18,32,.96)',
    borderColor: 'rgba(70,184,255,.36)',
    borderWidth: 1,
    padding: [10, 12],
    textStyle: { color: '#e4f0ff', fontSize: 12, fontFamily: FONT },
    axisPointer: { type: 'line', lineStyle: { color: 'rgba(120,190,255,.35)' } },
    extraCssText: 'box-shadow:0 14px 36px rgba(0,0,0,.5);border-radius:10px;'
  };
  const LEGEND = {
    top: 0,
    right: 0,
    icon: 'roundRect',
    itemWidth: 9,
    itemHeight: 9,
    itemGap: 14,
    textStyle: { color: '#9ab2cf', fontSize: 11, fontFamily: FONT }
  };
  const GRID = { left: 56, right: 30, top: 38, bottom: 34, containLabel: false };

  const charts = {};
  function setChart(id, option) {
    const dom = document.getElementById(id);
    if (!dom) return null;
    let chart = charts[id];
    if (!chart) {
      chart = echarts.init(dom, null, { renderer: 'canvas' });
      charts[id] = chart;
    }
    chart.setOption(option, true);
    return chart;
  }

  function tooltipRow(marker, name, value) {
    return `<div style="display:flex;justify-content:space-between;gap:22px;margin-top:3px;">` +
      `<span>${marker || ''}${esc(name)}</span><span style="color:#f3fbff;font-variant-numeric:tabular-nums;">${value}</span></div>`;
  }

  function gradientArea(colorTop, colorBottom) {
    return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
      { offset: 0, color: colorTop },
      { offset: 1, color: colorBottom }
    ]);
  }

  const kpi = T.ads_core_kpi[0];
  const totalGmv = N(kpi.gmv);
  const qualityTotal = N(kpi.dq_rule_cnt);
  const qualityPass = N(kpi.dq_pass_cnt);
  const qualityWarn = N(kpi.dq_warn_cnt);
  const qualityFail = N(kpi.dq_fail_cnt);

  /* ============================== 头部与 KPI ============================== */
  document.getElementById('batchLabel').textContent = '批次 dt=' + DATA.meta.dt + ' · 离线快照';
  document.getElementById('footerMeta').textContent = '批次 ' + DATA.meta.dt + ' · 数据来自 ' + DATA.meta.source;
  

  const kpiCards = [
    {
      label: 'GMV', value: (totalGmv / 1e8).toFixed(2), unit: '亿元', accent: C.cyan,
      sub: '有效订单金额合计 · ' + fmtMoney(totalGmv),
      tip: 'GMV = 有效订单 amount 合计；有效订单为 Paid / Shipped / Delivered，且不在隔离区。'
    },
    {
      label: '有效订单', value: (N(kpi.valid_order_cnt) / 1e4).toFixed(2), unit: '万笔', accent: C.blue,
      sub: '隔离 ' + fmtInt(kpi.quarantined_order_cnt) + ' 笔 · 隔离率 ' + fmtPct(kpi.quarantine_rate),
      tip: '有效订单 = 不在隔离区的 Paid / Shipped / Delivered 订单。'
    },
    {
      label: '购买用户', value: (N(kpi.buyer_cnt) / 1e4).toFixed(2), unit: '万人', accent: C.teal,
      sub: '复购用户 ' + fmtInt(kpi.repurchase_buyer_cnt) + ' 人',
      tip: '购买用户 = 至少有一笔有效订单的去重用户数。'
    },
    {
      label: '客单价 AOV', value: N(kpi.aov).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }), unit: '元', accent: C.gold,
      sub: 'GMV / 有效订单数',
      tip: 'AOV = GMV / 有效订单数。'
    },
    {
      label: 'ARPU', value: N(kpi.arpu).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }), unit: '元', accent: C.purple,
      sub: 'GMV / 购买用户数',
      tip: 'ARPU = GMV / 购买用户数（按有效购买用户口径，不是全量注册用户）。'
    },
    {
      label: '复购用户占比', value: (N(kpi.repurchase_rate) * 100).toFixed(2), unit: '%', accent: C.pink,
      sub: '购买用户中有效订单数 ≥ 2 的比例',
      tip: '复购率 = 有效订单数 ≥ 2 的购买用户数 / 购买用户数；本页整体复购率为用户级口径。'
    },
    {
      label: '隔离率', value: (N(kpi.quarantine_rate) * 100).toFixed(2), unit: '%', accent: C.coral,
      sub: '隔离 ' + fmtInt(kpi.quarantined_order_cnt) + ' / 源订单 ' + fmtInt(kpi.source_order_cnt),
      tip: '隔离率 = 隔离订单数 / 源订单总数；被剔除记录完整保留在 dwd_order_quarantine。'
    },
    {
      label: '好评率 · 均分', value: (N(kpi.good_review_rate) * 100).toFixed(2), unit: '%', accent: C.cyan,
      sub: '平均评分 ' + R(kpi.avg_rating, 2) + ' · 评论 ' + fmtInt(kpi.review_cnt) + ' 条',
      tip: '好评率 = 评分 ≥ 4 的评论数 / 全部评论数；平均评分为 1~5 分制均值。'
    }
  ];

  document.getElementById('kpiGrid').innerHTML = kpiCards.map((c) => `
    <article class="kpi-card" style="--accent:${c.accent}" title="${esc(c.tip)}">
      <div class="kpi-label"><span>${esc(c.label)}</span><i></i></div>
      <div class="kpi-value">${c.value}<span class="unit">${esc(c.unit)}</span></div>
      <div class="kpi-sub">${esc(c.sub)}</div>
    </article>`).join('');

  document.getElementById('qualityStrip').innerHTML = [
    { cls: 'good', value: qualityPass, title: 'PASS 规则', note: `共 ${qualityTotal} 条质量规则` },
    { cls: 'warn', value: qualityWarn, title: 'WARN 规则', note: 'DQ16 用户源统计不一致，已按明细重算' },
    { cls: 'cyan', value: qualityFail, title: '阻断级 FAIL', note: `接受率 ${fmtPct(kpi.dq_accept_rate)}（PASS+WARN）` },
    { cls: 'cyan', value: fmtInt(kpi.quarantined_order_cnt), title: '隔离订单', note: `隔离率 ${fmtPct(kpi.quarantine_rate)} · 8 类原因码已落地` }
  ].map((q) => `
    <div class="q-card ${q.cls}">
      <div class="q-value">${q.value}</div>
      <div class="q-copy"><strong>${esc(q.title)}</strong><span>${esc(q.note)}</span></div>
    </div>`).join('');

  document.getElementById('qualityAlert').innerHTML =
    '<strong>质量治理要点：</strong>DQ16 发现用户表累计购买次数、金额与有效订单明细不一致，DWD 已按明细重算并打标；' +
    '金额校验没有直接使用 <strong>amount = price × quantity</strong>，因为本批 <strong>115,025</strong> 条差异全部由促销折扣解释' +
    '（Coupon 0.90 / FlashSale 0.80 / FullDiscount 0.85），按促销折扣校验后金额异常为 <strong>0</strong>，避免了误隔离。' +
    '有效订单 + 隔离订单 = 源订单（324,526 + 57,761 = 382,287），守恒规则通过。';

  /* ============================== 01 经营走势 ============================== */
  const daily = T.dws_daily_active.map((r) => ({
    stat_date: r.stat_date,
    active_users: N(r.active_users),
    order_cnt: N(r.order_cnt),
    gmv: N(r.gmv),
    aov: N(r.aov)
  })).sort((a, b) => a.stat_date.localeCompare(b.stat_date));

  const catSorted = [...T.ads_category_performance].sort((a, b) => N(b.gmv_share) - N(a.gmv_share));
  const topCategory = catSorted[0];
  document.getElementById('conclOverview').innerHTML =
    `全周期有效订单 <strong>${fmtInt(kpi.valid_order_cnt)}</strong> 笔，GMV <strong>${fmtYi(totalGmv)}</strong>，` +
    `购买用户 <strong>${fmtInt(kpi.buyer_cnt)}</strong> 人；隔离率 <strong>${fmtPct(kpi.quarantine_rate)}</strong>。` +
    `品类贡献高度集中：<strong>${esc(topCategory.category)}</strong> 以 <strong>${fmtPct(topCategory.gmv_share)}</strong> 的 GMV 份额居首，` +
    `客单价 ${fmtMoney(topCategory.aov)}。`;

  function renderDailyTrend(days) {
    const rows = daily.slice(-days);
    const option = {
      animationDuration: 500,
      tooltip: {
        ...TOOLTIP,
        formatter: (ps) => {
          let html = `<div style="font-weight:600;margin-bottom:3px;">${ps[0].axisValue}</div>`;
          ps.forEach((p) => {
            const value = p.seriesName === 'GMV' ? fmtMoney(p.value) : fmtInt(p.value);
            html += tooltipRow(p.marker, p.seriesName, value);
          });
          return html;
        }
      },
      legend: { ...LEGEND },
      grid: { left: 64, right: 54, top: 40, bottom: 36 },
      xAxis: {
        type: 'category',
        data: rows.map((r) => r.stat_date),
        boundaryGap: true,
        ...AXIS,
        axisLabel: { ...AXIS.axisLabel, formatter: (v) => v.slice(5), interval: 'auto' }
      },
      yAxis: [
        {
          type: 'value',
          name: 'GMV',
          nameTextStyle: { color: C.faint, fontSize: 10, padding: [0, 0, 0, -18] },
          ...AXIS,
          axisLabel: { ...AXIS.axisLabel, formatter: fmtAxisMoney }
        },
        {
          type: 'value',
          name: '订单',
          nameTextStyle: { color: C.faint, fontSize: 10, padding: [0, -12, 0, 0] },
          ...AXIS,
          splitLine: { show: false },
          axisLabel: { ...AXIS.axisLabel, formatter: fmtAxisQty }
        }
      ],
      series: [
        {
          name: 'GMV',
          type: 'line',
          smooth: 0.25,
          symbol: 'none',
          yAxisIndex: 0,
          lineStyle: { color: C.cyan, width: 2.4, shadowColor: 'rgba(55,214,255,.35)', shadowBlur: 12 },
          itemStyle: { color: C.cyan },
          areaStyle: {
            color: gradientArea('rgba(55,214,255,.28)', 'rgba(55,214,255,.01)')
          },
          data: rows.map((r) => r.gmv)
        },
        {
          name: '有效订单数',
          type: 'bar',
          yAxisIndex: 1,
          barMaxWidth: 7,
          itemStyle: { color: 'rgba(91,140,255,.42)', borderRadius: [2, 2, 0, 0] },
          data: rows.map((r) => r.order_cnt)
        }
      ]
    };
    setChart('chartDaily', option);
  }
  renderDailyTrend(365);

  document.querySelectorAll('#dailyRange .seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#dailyRange .seg-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      renderDailyTrend(N(btn.dataset.days));
    });
  });

  /* ============================== 02 日活与复购 ============================== */
  const dauDates = daily.map((r) => r.stat_date);
  const dauValues = daily.map((r) => r.active_users);
  const ma7 = dauValues.map((_, i) => {
    const start = Math.max(0, i - 6);
    const chunk = dauValues.slice(start, i + 1);
    return chunk.reduce((a, b) => a + b, 0) / chunk.length;
  });
  setChart('chartDau', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      formatter: (ps) => {
        let html = `<div style="font-weight:600;margin-bottom:3px;">${ps[0].axisValue}</div>`;
        ps.forEach((p) => html += tooltipRow(p.marker, p.seriesName, fmtInt(p.value)));
        return html;
      }
    },
    legend: { ...LEGEND },
    grid: { left: 52, right: 22, top: 34, bottom: 44 },
    xAxis: {
      type: 'category',
      data: dauDates,
      boundaryGap: false,
      ...AXIS,
      axisLabel: { ...AXIS.axisLabel, formatter: (v) => v.slice(5), interval: 30 }
    },
    yAxis: { type: 'value', ...AXIS, axisLabel: { ...AXIS.axisLabel, formatter: fmtInt } },
    dataZoom: [{ type: 'inside', start: 0, end: 100 }],
    series: [
      {
        name: '有效购买用户',
        type: 'line',
        smooth: 0.25,
        symbol: 'none',
        lineStyle: { color: C.cyan, width: 1.7 },
        areaStyle: { color: gradientArea('rgba(55,214,255,.18)', 'rgba(55,214,255,.01)') },
        data: dauValues
      },
      {
        name: '7日均线',
        type: 'line',
        smooth: 0.3,
        symbol: 'none',
        lineStyle: { color: C.gold, width: 1.8, type: 'dashed' },
        data: ma7
      }
    ]
  });

  function avgByMonth(month) {
    const rows = daily.filter((r) => r.stat_date.startsWith(month));
    return rows.length ? rows.reduce((s, r) => s + r.active_users, 0) / rows.length : 0;
  }
  const peakRow = daily.reduce((a, b) => (b.active_users > a.active_users ? b : a), daily[0]);
  const decAvg = avgByMonth('2024-12');
  const janAvg = avgByMonth('2024-01');
  document.getElementById('conclDau').innerHTML =
    `2024-12 日均有效购买用户 <strong>${fmtInt(decAvg)}</strong> 人，约为 2024-01 的 <strong>${R(decAvg / Math.max(janAvg, 1), 1)}</strong> 倍；` +
    `单日峰值 <strong>${fmtInt(peakRow.active_users)}</strong> 人出现在 ${peakRow.stat_date}。` +
    `整体呈持续攀升，2025-01 仅含 1~2 日数据，末尾回落需谨慎解读。`;

  const monthly = T.dws_monthly_repurchase
    .filter((r) => N(r.is_partial_month) === 0)
    .map((r) => ({
      stat_month: r.stat_month,
      label: String(parseInt(r.stat_month.slice(5, 7), 10)) + '月',
      buyer_cnt: N(r.buyer_cnt),
      repeat_buyer_cnt: N(r.repeat_buyer_cnt),
      repurchase_rate: N(r.repurchase_rate),
      order_cnt: N(r.order_cnt)
    }))
    .sort((a, b) => a.stat_month.localeCompare(b.stat_month));
  setChart('chartRepurchase', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      formatter: (ps) => {
        const row = monthly.find((m) => m.label === ps[0].axisValue);
        let html = `<div style="font-weight:600;margin-bottom:3px;">${row ? row.stat_month : ps[0].axisValue}</div>`;
        ps.forEach((p) => {
          const v = p.seriesName === '复购率' ? fmtPctNum(p.value) : fmtInt(p.value);
          html += tooltipRow(p.marker, p.seriesName, v);
        });
        if (row) {
          html += tooltipRow('', '复购用户', fmtInt(row.repeat_buyer_cnt));
          html += tooltipRow('', '有效订单', fmtInt(row.order_cnt));
        }
        return html;
      }
    },
    legend: { ...LEGEND },
    grid: { left: 52, right: 48, top: 38, bottom: 30 },
    xAxis: { type: 'category', data: monthly.map((m) => m.label), ...AXIS },
    yAxis: [
      { type: 'value', ...AXIS, axisLabel: { ...AXIS.axisLabel, formatter: fmtAxisQty } },
      {
        type: 'value', min: 0, max: 70, ...AXIS, splitLine: { show: false },
        axisLabel: { ...AXIS.axisLabel, formatter: (v) => v + '%' }
      }
    ],
    series: [
      {
        name: '购买用户',
        type: 'bar',
        barMaxWidth: 22,
        itemStyle: { color: 'rgba(91,140,255,.62)', borderRadius: [4, 4, 0, 0] },
        data: monthly.map((m) => m.buyer_cnt)
      },
      {
        name: '复购率',
        type: 'line',
        yAxisIndex: 1,
        smooth: 0.2,
        symbol: 'circle',
        symbolSize: 7,
        lineStyle: { color: C.gold, width: 2.2 },
        itemStyle: { color: C.gold, borderColor: '#0b1b30', borderWidth: 2 },
        data: monthly.map((m) => +(m.repurchase_rate * 100).toFixed(2))
      }
    ]
  });
  const firstMonth = monthly[0];
  const lastMonth = monthly[monthly.length - 1];
  const maxMonth = monthly.reduce((a, b) => (b.repurchase_rate > a.repurchase_rate ? b : a), monthly[0]);
  document.getElementById('conclRepurchase').innerHTML =
    `月度复购率从 1 月的 <strong>${fmtPct(firstMonth.repurchase_rate)}</strong> 上升到 12 月的 <strong>${fmtPct(lastMonth.repurchase_rate)}</strong>，` +
    `全年最高为 <strong>${maxMonth.label}</strong> 的 <strong>${fmtPct(maxMonth.repurchase_rate)}</strong>。` +
    `复购率上升与购买用户扩张同步，说明新增用户中留存再购的比例在提升；此口径是“当月内复购”，不同于 KPI 中的全年用户级复购率。`;

  /* ============================== 03 活跃分层 ============================== */
  const activity = [...T.ads_activity_level_dist].sort((a, b) => N(a.tier_order) - N(b.tier_order));
  const totalRegistered = activity.reduce((s, r) => s + N(r.user_cnt), 0);
  setChart('chartTierDonut', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      trigger: 'item',
      formatter: (p) => {
        const row = activity.find((a) => a.activity_tier === p.name);
        if (!row) return p.name;
        return `<div style="font-weight:600;margin-bottom:3px;">${esc(row.activity_tier)}</div>` +
          tooltipRow(p.marker, '用户数', fmtInt(row.user_cnt) + ' 人') +
          tooltipRow('', '用户占比', fmtPct(row.user_share)) +
          tooltipRow('', '购买用户', fmtInt(row.buyer_cnt) + ' 人') +
          tooltipRow('', 'GMV 占比', fmtPct(row.gmv_share));
      }
    },
    title: {
      text: fmtInt(totalRegistered),
      subtext: '注册用户',
      left: 'center',
      top: '40%',
      textAlign: 'center',
      textStyle: { color: '#effaff', fontSize: 25, fontWeight: 700, fontFamily: FONT },
      subtextStyle: { color: C.faint, fontSize: 11, fontFamily: FONT }
    },
    series: [{
      type: 'pie',
      radius: ['53%', '74%'],
      center: ['50%', '48%'],
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#0b1b30', borderWidth: 2, borderRadius: 4 },
      label: {
        color: '#bcd0e8',
        fontSize: 11,
        fontFamily: FONT,
        formatter: (p) => `${p.name}\n${fmtPct(p.data.share, 1)}`
      },
      labelLine: { length: 10, length2: 9, lineStyle: { color: 'rgba(138,170,207,.35)' } },
      data: activity.map((r) => ({
        name: r.activity_tier,
        value: N(r.user_cnt),
        share: N(r.user_share),
        itemStyle: { color: TIER_COLORS[r.activity_tier] || C.blue }
      }))
    }]
  });

  const middle = activity.find((r) => r.activity_tier === '中活跃');
  const sleeper = activity.find((r) => r.activity_tier === '沉睡');
  document.getElementById('conclTier').innerHTML =
    `中活跃用户最多（<strong>${fmtInt(middle.user_cnt)}</strong> 人，占 <strong>${fmtPct(middle.user_share)}</strong>）；` +
    `沉睡用户 <strong>${fmtInt(sleeper.user_cnt)}</strong> 人，其中 ${fmtInt(N(sleeper.user_cnt) - N(sleeper.buyer_cnt))} 人从未有效购买。` +
    `高活跃仅占 ${fmtPct(activity.find((r) => r.activity_tier === '高活跃').user_share)}，但它是最近 30 天仍有复购的核心客群。`;

  setChart('chartTierGmv', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      formatter: (ps) => {
        const row = activity.find((a) => a.activity_tier === ps[0].axisValue);
        let html = `<div style="font-weight:600;margin-bottom:3px;">${esc(ps[0].axisValue)}</div>`;
        ps.forEach((p) => html += tooltipRow(p.marker, p.seriesName, fmtPctNum(p.value, 1)));
        if (row) {
          html += tooltipRow('', 'GMV', fmtMoney(row.gmv));
          html += tooltipRow('', '人均 GMV', fmtMoney(row.avg_gmv_per_user));
        }
        return html;
      }
    },
    legend: { ...LEGEND },
    grid: { left: 46, right: 18, top: 38, bottom: 30 },
    xAxis: { type: 'category', data: activity.map((r) => r.activity_tier), ...AXIS },
    yAxis: { type: 'value', ...AXIS, axisLabel: { ...AXIS.axisLabel, formatter: (v) => v + '%' } },
    series: [
      {
        name: '用户占比',
        type: 'bar',
        barMaxWidth: 26,
        barGap: '18%',
        itemStyle: { color: 'rgba(91,140,255,.68)', borderRadius: [4, 4, 0, 0] },
        label: { show: true, position: 'top', color: '#a9c4e4', fontSize: 10.5, formatter: (p) => fmtPctNum(p.value, 1) },
        data: activity.map((r) => +(N(r.user_share) * 100).toFixed(2))
      },
      {
        name: 'GMV占比',
        type: 'bar',
        barMaxWidth: 26,
        itemStyle: { color: 'rgba(50,224,179,.78)', borderRadius: [4, 4, 0, 0] },
        label: { show: true, position: 'top', color: '#8fe7d2', fontSize: 10.5, formatter: (p) => fmtPctNum(p.value, 1) },
        data: activity.map((r) => +(N(r.gmv_share) * 100).toFixed(2))
      }
    ]
  });
  document.getElementById('conclTierGmv').innerHTML =
    `中活跃以 <strong>${fmtPct(middle.user_share)}</strong> 的用户贡献了 <strong>${fmtPct(middle.gmv_share)}</strong> 的 GMV，是基本盘；` +
    `沉睡用户占 <strong>${fmtPct(sleeper.user_share)}</strong>，GMV 贡献仅 <strong>${fmtPct(sleeper.gmv_share)}</strong>，应优先用召回活动唤醒。` +
    `高活跃以 ${fmtPct(activity.find((r) => r.activity_tier === '高活跃').user_share)} 的用户贡献 ${fmtPct(activity.find((r) => r.activity_tier === '高活跃').gmv_share)}，人均 GMV 最高。`;

  /* ============================== 04 商品与品类 ============================== */
  const products = T.dws_product_rank.map((r) => ({
    product_id: r.product_id,
    product_name: r.product_name,
    brand: r.brand,
    category: r.category,
    gmv: N(r.gmv),
    sales_qty: N(r.sales_qty),
    order_cnt: N(r.order_cnt),
    buyer_cnt: N(r.buyer_cnt),
    gmv_rank: N(r.gmv_rank),
    qty_rank: N(r.qty_rank)
  }));
  const totalProductGmv = products.reduce((s, r) => s + r.gmv, 0);
  const totalProductQty = products.reduce((s, r) => s + r.sales_qty, 0);

  function renderTop20(metric) {
    const sorted = [...products].sort((a, b) => (metric === 'gmv' ? a.gmv_rank - b.gmv_rank : a.qty_rank - b.qty_rank)).slice(0, 20);
    const labels = sorted.map((r) => `${r.product_name} (${r.product_id})`);
    const values = sorted.map((r) => (metric === 'gmv' ? r.gmv : r.sales_qty));
    setChart('chartTop20', {
      animationDuration: 500,
      tooltip: {
        trigger: 'axis',
        ...TOOLTIP,
        formatter: (ps) => {
          const p = ps[0];
          const row = sorted[p.dataIndex];
          return `<div style="font-weight:600;margin-bottom:3px;">${esc(row.product_name)}</div>` +
            `<div style="color:#8ea9c9;font-size:11px;margin-bottom:4px;">${esc(row.brand)} · ${esc(row.category)} · #${row.product_id}</div>` +
            tooltipRow(p.marker, metric === 'gmv' ? 'GMV' : '销量', metric === 'gmv' ? fmtMoney(row.gmv) : fmtInt(row.sales_qty) + ' 件') +
            tooltipRow('', '全站 GMV 份额', fmtPct(row.gmv / totalProductGmv)) +
            tooltipRow('', '有效订单', fmtInt(row.order_cnt) + ' 笔') +
            tooltipRow('', '购买用户', fmtInt(row.buyer_cnt) + ' 人');
        }
      },
      grid: { left: 14, right: 30, top: 8, bottom: 10, containLabel: true },
      xAxis: {
        type: 'value', ...AXIS,
        axisLabel: { ...AXIS.axisLabel, formatter: metric === 'gmv' ? fmtAxisMoney : fmtAxisQty }
      },
      yAxis: {
        type: 'category', data: labels, inverse: true, ...AXIS,
        axisLabel: { ...AXIS.axisLabel, fontSize: 10.5, width: 235, overflow: 'truncate' },
        splitLine: { show: false }
      },
      series: [{
        type: 'bar',
        barMaxWidth: 13,
        data: values,
        itemStyle: {
          borderRadius: [0, 5, 5, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: 'rgba(91,140,255,.42)' },
            { offset: 1, color: metric === 'gmv' ? '#37d6ff' : '#32e0b3' }
          ])
        }
      }]
    });
    const top = sorted[0];
    const top20Gmv = sorted.reduce((s, r) => s + r.gmv, 0);
    const catCounts = sorted.reduce((m, r) => { m[r.category] = (m[r.category] || 0) + 1; return m; }, {});
    const catText = Object.entries(catCounts).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${v} 席`).join('、');
    if (metric === 'gmv') {
      document.getElementById('conclTop20').innerHTML =
        `GMV 第 1 名：<strong>${esc(top.product_name)}</strong>（#${top.product_id}），GMV <strong>${fmtMoney(top.gmv)}</strong>，` +
        `占全站 <strong>${fmtPct(top.gmv / totalProductGmv)}</strong>；TOP20 合计占 <strong>${fmtPct(top20Gmv / totalProductGmv)}</strong>。` +
        `榜单结构：${catText}。`;
    } else {
      document.getElementById('conclTop20').innerHTML =
        `销量第 1 名：<strong>${esc(top.product_name)}</strong>（#${top.product_id}），销量 <strong>${fmtInt(top.sales_qty)}</strong> 件；` +
        `该商品 GMV 为 ${fmtMoney(top.gmv)}。销量 TOP20 结构：${catText}。GMV 榜与销量榜的差异说明高客单价品类与高频低价品类需分开运营。`;
    }
  }
  renderTop20('gmv');
  document.querySelectorAll('#productMetric .seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#productMetric .seg-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      renderTop20(btn.dataset.metric);
    });
  });

  const catRows = [...T.ads_category_performance].sort((a, b) => N(b.gmv) - N(a.gmv));
  setChart('chartCategoryMix', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      trigger: 'item',
      formatter: (p) => {
        const row = catRows.find((c) => c.category === p.name);
        if (!row) return p.name;
        return `<div style="font-weight:600;margin-bottom:3px;">${esc(row.category)}</div>` +
          tooltipRow(p.marker, 'GMV', fmtMoney(row.gmv)) +
          tooltipRow('', 'GMV 份额', fmtPct(row.gmv_share)) +
          tooltipRow('', '客单价', fmtMoney(row.aov)) +
          tooltipRow('', '好评率', fmtPct(row.positive_rate)) +
          tooltipRow('', '评论数', fmtInt(row.review_cnt) + ' 条');
      }
    },
    title: {
      text: fmtYi(totalGmv),
      subtext: '全站 GMV',
      left: 'center',
      top: '41%',
      textAlign: 'center',
      textStyle: { color: '#effaff', fontSize: 22, fontWeight: 700, fontFamily: FONT },
      subtextStyle: { color: C.faint, fontSize: 11, fontFamily: FONT }
    },
    series: [{
      type: 'pie',
      radius: ['52%', '73%'],
      center: ['50%', '50%'],
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#0b1b30', borderWidth: 2, borderRadius: 4 },
      label: {
        color: '#bcd0e8', fontSize: 11, fontFamily: FONT,
        formatter: (p) => `${p.name}\n${fmtPct(p.data.share, 1)}`
      },
      labelLine: { length: 9, length2: 8, lineStyle: { color: 'rgba(138,170,207,.35)' } },
      data: catRows.map((r) => ({
        name: r.category, value: N(r.gmv), share: N(r.gmv_share),
        itemStyle: { color: CATEGORY_COLORS[r.category] || C.blue }
      }))
    }]
  });
  const lowestCategory = catRows[catRows.length - 1];
  const maxAovCategory = catRows.reduce((a, b) => (N(b.aov) > N(a.aov) ? b : a), catRows[0]);
  document.getElementById('conclCategory').innerHTML =
    `<strong>${esc(topCategory.category)}</strong> 以 <strong>${fmtPct(topCategory.gmv_share)}</strong> 的 GMV 份额占据绝对主导，` +
    `客单价 ${fmtMoney(topCategory.aov)}；其余四类合计仅 ${fmtPct(1 - N(topCategory.gmv_share))}。` +
    `最低为 <strong>${esc(lowestCategory.category)}</strong>（${fmtPct(lowestCategory.gmv_share)}），` +
    `最高客单价品类为 ${esc(maxAovCategory.category)}（${fmtMoney(maxAovCategory.aov)}）。`;

  /* ============================== 05 RFM ============================== */
  const rfm = [...T.ads_rfm_structure].sort((a, b) => N(a.segment_order) - N(b.segment_order));
  const totalRfmUsers = rfm.reduce((s, r) => s + N(r.user_cnt), 0);
  setChart('chartRfmDonut', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      trigger: 'item',
      formatter: (p) => {
        const row = rfm.find((r) => r.segment === p.name);
        if (!row) return p.name;
        return `<div style="font-weight:600;margin-bottom:3px;">${esc(row.segment)}</div>` +
          tooltipRow(p.marker, '用户数', fmtInt(row.user_cnt) + ' 人') +
          tooltipRow('', '用户占比', fmtPct(row.user_share)) +
          tooltipRow('', 'GMV', fmtMoney(row.gmv)) +
          tooltipRow('', 'GMV 占比', fmtPct(row.gmv_share));
      }
    },
    title: {
      text: fmtInt(totalRfmUsers),
      subtext: '购买用户',
      left: '36%',
      top: '41%',
      textAlign: 'center',
      textStyle: { color: '#effaff', fontSize: 23, fontWeight: 700, fontFamily: FONT },
      subtextStyle: { color: C.faint, fontSize: 11, fontFamily: FONT }
    },
    legend: {
      orient: 'vertical', right: 2, top: 'center', itemWidth: 9, itemHeight: 9, itemGap: 11,
      textStyle: { color: '#9ab2cf', fontSize: 10.5, fontFamily: FONT }
    },
    series: [{
      type: 'pie',
      radius: ['52%', '73%'],
      center: ['36%', '48%'],
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#0b1b30', borderWidth: 2, borderRadius: 3 },
      label: { show: false },
      labelLine: { show: false },
      data: rfm.map((r) => ({
        name: r.segment, value: N(r.user_cnt),
        itemStyle: { color: SEGMENT_COLORS[r.segment] || C.blue }
      }))
    }]
  });
  const importantValue = rfm.find((r) => r.segment === '重要价值客户');
  const importantKeep = rfm.find((r) => r.segment === '重要保持客户');
  const importantRetain = rfm.find((r) => r.segment === '重要挽留客户');
  const lowRetain = rfm.find((r) => r.segment === '一般挽留客户');
  document.getElementById('conclRfm').innerHTML =
    `<strong>${esc(importantValue.segment)}</strong> 占 ${fmtPct(importantValue.user_share)} 的用户，贡献 ${fmtPct(importantValue.gmv_share)} 的 GMV；` +
    `重要保持客户 ${fmtPct(importantKeep.user_share)} / ${fmtPct(importantKeep.gmv_share)}，重要挽留客户 ${fmtPct(importantRetain.user_share)} / ${fmtPct(importantRetain.gmv_share)}。` +
    `一般挽留客户人数最多（${fmtPct(lowRetain.user_share)}），但 GMV 贡献仅 ${fmtPct(lowRetain.gmv_share)}，是低成本触达与召回的主要对象。`;

  setChart('chartRfmGmv', {
    animationDuration: 500,
    tooltip: {
      trigger: 'axis',
      ...TOOLTIP,
      formatter: (ps) => {
        const p = ps[0];
        const row = rfm[p.dataIndex];
        return `<div style="font-weight:600;margin-bottom:3px;">${esc(row.segment)}</div>` +
          tooltipRow(p.marker, 'GMV', fmtMoney(row.gmv)) +
          tooltipRow('', 'GMV 占比', fmtPct(row.gmv_share)) +
          tooltipRow('', '用户数', fmtInt(row.user_cnt) + ' 人') +
          tooltipRow('', '平均频次', R(row.avg_frequency, 2) + ' 次') +
          tooltipRow('', '平均最近购买', R(row.avg_recency_days, 1) + ' 天前');
      }
    },
    grid: { left: 98, right: 58, top: 8, bottom: 10, containLabel: false },
    xAxis: { type: 'value', ...AXIS, axisLabel: { ...AXIS.axisLabel, formatter: (v) => v + '%' } },
    yAxis: {
      type: 'category', data: rfm.map((r) => r.segment), inverse: true, ...AXIS,
      axisLabel: { ...AXIS.axisLabel, fontSize: 11, color: '#b9cde6' },
      splitLine: { show: false }
    },
    series: [{
      type: 'bar',
      barMaxWidth: 15,
      data: rfm.map((r) => ({
        value: +(N(r.gmv_share) * 100).toFixed(2),
        itemStyle: { color: SEGMENT_COLORS[r.segment] || C.blue, borderRadius: [0, 4, 4, 0] }
      })),
      label: { show: true, position: 'right', color: '#b9cde6', fontSize: 10.5, formatter: (p) => fmtPctNum(p.value, 1) }
    }]
  });
  document.getElementById('conclRfmGmv').innerHTML =
    `前三大价值来源为 ${esc(importantValue.segment)}（${fmtPct(importantValue.gmv_share)}）、` +
    `${esc(importantKeep.segment)}（${fmtPct(importantKeep.gmv_share)}）和 ${esc(importantRetain.segment)}（${fmtPct(importantRetain.gmv_share)}）；` +
    `三者合计贡献 <strong>${fmtPct(N(importantValue.gmv_share) + N(importantKeep.gmv_share) + N(importantRetain.gmv_share))}</strong> 的 GMV。` +
    `运营优先级：先保重要保持/挽留的存量高价值用户，再对一般挽留做低成本召回。`;

  /* ============================== 06 口碑 ============================== */
  const sentiment = [...T.dws_category_sentiment].sort((a, b) => N(a.positive_rate) - N(b.positive_rate));
  setChart('chartSentiment', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      formatter: (ps) => {
        const row = sentiment.find((s) => s.category === ps[0].axisValue);
        let html = `<div style="font-weight:600;margin-bottom:3px;">${esc(ps[0].axisValue)}</div>`;
        ps.forEach((p) => html += tooltipRow(p.marker, p.seriesName, fmtPctNum(p.value, 1)));
        if (row) {
          html += tooltipRow('', '平均评分', R(row.avg_rating, 2) + ' 分');
          html += tooltipRow('', '评论总数', fmtInt(row.review_cnt) + ' 条');
        }
        return html;
      }
    },
    legend: { ...LEGEND },
    grid: { left: 48, right: 20, top: 38, bottom: 34 },
    xAxis: { type: 'category', data: sentiment.map((r) => r.category), ...AXIS },
    yAxis: { type: 'value', max: 100, ...AXIS, axisLabel: { ...AXIS.axisLabel, formatter: (v) => v + '%' } },
    series: [
      {
        name: '好评', type: 'bar', stack: 'senti', barMaxWidth: 38,
        itemStyle: { color: 'rgba(50,224,179,.82)' },
        data: sentiment.map((r) => +(N(r.positive_rate) * 100).toFixed(2))
      },
      {
        name: '中评', type: 'bar', stack: 'senti', barMaxWidth: 38,
        itemStyle: { color: 'rgba(255,200,87,.88)' },
        data: sentiment.map((r) => +(N(r.neutral_rate) * 100).toFixed(2))
      },
      {
        name: '差评', type: 'bar', stack: 'senti', barMaxWidth: 38,
        itemStyle: { color: 'rgba(255,125,125,.88)' },
        data: sentiment.map((r) => +(N(r.negative_rate) * 100).toFixed(2))
      }
    ]
  });

  const bestSentiment = sentiment.reduce((a, b) => (N(b.positive_rate) > N(a.positive_rate) ? b : a), sentiment[0]);
  const worstSentiment = sentiment[0];
  document.getElementById('conclSentiment').innerHTML =
    `五个品类的正面评价占比集中在 <strong>${fmtPct(worstSentiment.positive_rate)}</strong> ~ <strong>${fmtPct(bestSentiment.positive_rate)}</strong> 之间，` +
    `整体口碑较稳定；<strong>${esc(bestSentiment.category)}</strong> 好评率最高（${fmtPct(bestSentiment.positive_rate)}），` +
    `<strong>${esc(worstSentiment.category)}</strong> 最低（${fmtPct(worstSentiment.positive_rate)}，均分 ${R(worstSentiment.avg_rating, 2)}）。` +
    `差评率最高的是 ${esc([...sentiment].sort((a, b) => N(b.negative_rate) - N(a.negative_rate))[0].category)}，是售后与详情页优化的优先对象。`;

  const bubbleRows = [...T.ads_category_performance].sort((a, b) => N(b.gmv) - N(a.gmv));
  setChart('chartCategoryBubble', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      trigger: 'item',
      formatter: (p) => {
        const row = bubbleRows[p.dataIndex];
        return `<div style="font-weight:600;margin-bottom:3px;">${esc(row.category)}</div>` +
          tooltipRow('', '客单价', fmtMoney(row.aov)) +
          tooltipRow('', '好评率', fmtPct(row.positive_rate)) +
          tooltipRow('', 'GMV', fmtMoney(row.gmv)) +
          tooltipRow('', 'GMV 份额', fmtPct(row.gmv_share)) +
          tooltipRow('', '有效订单', fmtInt(row.order_cnt) + ' 笔');
      }
    },
    grid: { left: 56, right: 30, top: 28, bottom: 44 },
    xAxis: {
      type: 'log', min: 80, max: 10000, ...AXIS,
      name: '客单价（AOV，对数刻度）',
      nameLocation: 'middle', nameGap: 28,
      nameTextStyle: { color: C.faint, fontSize: 11, fontFamily: FONT },
      axisLabel: { ...AXIS.axisLabel, formatter: (v) => (v >= 1000 ? (v / 1000) + 'k' : v) }
    },
    yAxis: {
      type: 'value', min: 79, max: 80.6, interval: 0.4, ...AXIS,
      name: '好评率',
      nameTextStyle: { color: C.faint, fontSize: 11, fontFamily: FONT },
      axisLabel: { ...AXIS.axisLabel, formatter: (v) => N(v).toFixed(1) + '%' }
    },
    series: [{
      type: 'scatter',
      data: bubbleRows.map((r) => ({
        name: r.category,
        value: [N(r.aov), +(N(r.positive_rate) * 100).toFixed(2)],
        share: N(r.gmv_share)
      })),
      symbolSize: (val, params) => Math.max(18, Math.sqrt(params.data.share) * 72),
      itemStyle: {
        borderColor: 'rgba(255,255,255,.55)', borderWidth: 1,
        shadowBlur: 18, shadowColor: 'rgba(55,214,255,.18)',
        color: (p) => CATEGORY_COLORS[p.name] || C.blue
      },
      label: {
        show: true, position: 'top', color: '#dcecff', fontSize: 11, fontFamily: FONT,
        formatter: (p) => p.name
      },
      labelLayout: { hideOverlap: true },
      markLine: {
        symbol: 'none', silent: true,
        lineStyle: { color: 'rgba(255,200,87,.6)', type: 'dashed', width: 1.2 },
        label: {
          color: '#ffd987', fontSize: 10, position: 'insideEndTop',
          formatter: `全站 ${fmtPct(kpi.good_review_rate)}`
        },
        data: [{ yAxis: +(N(kpi.good_review_rate) * 100).toFixed(2) }]
      }
    }]
  });
  document.getElementById('conclCategoryBubble').innerHTML =
    `<strong>${esc(bestSentiment.category)}</strong> 的好评率最高（${fmtPct(bestSentiment.positive_rate)}），` +
    `<strong>${esc(worstSentiment.category)}</strong> 最低（${fmtPct(worstSentiment.positive_rate)}）；` +
    `3C 电子客单价最高（${fmtMoney(catRows.find((r) => r.category === '3C电子').aov)}），但好评率 ${fmtPct(catRows.find((r) => r.category === '3C电子').positive_rate)} 处于中游，` +
    `高客单价需要更稳的口碑支撑。`;

  /* ============================== 07 渠道 ============================== */
  const channels = [...T.dws_channel_conversion].sort((a, b) => N(b.gmv) - N(a.gmv));
  const channelTotals = channels.reduce((acc, r) => {
    acc.register += N(r.register_users);
    acc.buyers += N(r.buyer_users);
    acc.repeat += N(r.repeat_buyers);
    acc.clicks += N(r.avg_clicks) * N(r.register_users);
    acc.carts += N(r.avg_carts) * N(r.register_users);
    acc.gmv += N(r.gmv);
    return acc;
  }, { register: 0, buyers: 0, repeat: 0, clicks: 0, carts: 0, gmv: 0 });
  setChart('chartFunnel', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      trigger: 'item',
      formatter: (p) => {
        const base = channelTotals.register;
        return `<div style="font-weight:600;margin-bottom:3px;">${esc(p.name)}</div>` +
          tooltipRow('', '人数', fmtInt(p.value) + ' 人') +
          tooltipRow('', '占注册用户', fmtPct(p.value / base));
      }
    },
    series: [{
      type: 'funnel',
      left: '8%', right: '8%', top: 8, bottom: 8,
      minSize: '32%', maxSize: '96%', sort: 'descending', gap: 4,
      label: {
        show: true, position: 'inside', color: '#f4fbff', fontSize: 12, fontFamily: FONT, lineHeight: 18,
        formatter: (p) => `${p.name}\n${fmtInt(p.value)} 人`
      },
      labelLine: { show: false },
      itemStyle: { borderColor: '#0b1b30', borderWidth: 2 },
      data: [
        { name: '注册用户', value: channelTotals.register, itemStyle: { color: 'rgba(91,140,255,.75)' } },
        { name: '有效购买用户', value: channelTotals.buyers, itemStyle: { color: 'rgba(55,214,255,.75)' } },
        { name: '复购用户', value: channelTotals.repeat, itemStyle: { color: 'rgba(50,224,179,.78)' } }
      ]
    }]
  });
  document.getElementById('conclFunnel').innerHTML =
    `注册 → 有效购买转化率 <strong>${fmtPct(channelTotals.buyers / channelTotals.register)}</strong>，` +
    `购买 → 复购转化率 <strong>${fmtPct(channelTotals.repeat / channelTotals.buyers)}</strong>；` +
    `累计行为口径的点击→加购率为 ${fmtPct(channelTotals.carts / channelTotals.clicks)}、加购→下单率为 ${fmtPct(N(kpi.valid_order_cnt) / channelTotals.carts)}。` +
    `click/cart 在用户表里是累计值且所有用户均大于 0，因此漏斗采用用户级口径，避免“点击→加购 100%”的伪转化。`;

  setChart('chartChannelGmv', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      trigger: 'item',
      formatter: (p) => {
        const row = channels.find((c) => c.register_channel === p.name);
        if (!row) return p.name;
        return `<div style="font-weight:600;margin-bottom:3px;">${esc(row.register_channel)}</div>` +
          tooltipRow(p.marker, 'GMV', fmtMoney(row.gmv)) +
          tooltipRow('', 'GMV 份额', fmtPct(row.gmv_share)) +
          tooltipRow('', '注册用户', fmtInt(row.register_users) + ' 人') +
          tooltipRow('', '购买用户', fmtInt(row.buyer_users) + ' 人');
      }
    },
    title: {
      text: fmtYi(channelTotals.gmv),
      subtext: '全站 GMV',
      left: 'center',
      top: '40%',
      textAlign: 'center',
      textStyle: { color: '#effaff', fontSize: 20, fontWeight: 700, fontFamily: FONT },
      subtextStyle: { color: C.faint, fontSize: 10, fontFamily: FONT }
    },
    series: [{
      type: 'pie',
      radius: ['50%', '72%'],
      center: ['50%', '50%'],
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#0b1b30', borderWidth: 2, borderRadius: 3 },
      label: {
        color: '#bcd0e8', fontSize: 10.5, fontFamily: FONT,
        formatter: (p) => `${p.name}\n${fmtPct(p.data.share, 1)}`
      },
      labelLine: { length: 8, length2: 7, lineStyle: { color: 'rgba(138,170,207,.35)' } },
      data: channels.map((r, i) => ({
        name: r.register_channel, value: N(r.gmv), share: N(r.gmv_share),
        itemStyle: { color: CHANNEL_COLORS[i % CHANNEL_COLORS.length] }
      }))
    }]
  });
  const channelTop = channels[0];
  const arpuTop = [...channels].sort((a, b) => N(b.arpu) - N(a.arpu))[0];
  const channelSecond = channels[1];
  const channelThird = channels[2];
  document.getElementById('conclChannelGmv').innerHTML =
    `<strong>${esc(channelTop.register_channel)}</strong> 贡献 ${fmtPct(channelTop.gmv_share)} 的 GMV，` +
    `${esc(channelSecond.register_channel)}（${fmtPct(channelSecond.gmv_share)}）和 ` +
    `${esc(channelThird.register_channel)}（${fmtPct(channelThird.gmv_share)}）紧随其后；` +
    `ARPU 最高的是 <strong>${esc(arpuTop.register_channel)}</strong>（${fmtMoney(arpuTop.arpu)}）。Referral 规模小但转化质量接近，可作为增量渠道测试。`;

  setChart('chartChannelConv', {
    animationDuration: 500,
    tooltip: {
      ...TOOLTIP,
      formatter: (ps) => {
        let html = `<div style="font-weight:600;margin-bottom:3px;">${esc(ps[0].axisValue)}</div>`;
        ps.forEach((p) => html += tooltipRow(p.marker, p.seriesName, fmtPctNum(p.value)));
        return html;
      }
    },
    legend: { ...LEGEND, top: 0, right: 0, itemGap: 10 },
    grid: { left: 44, right: 16, top: 46, bottom: 46 },
    xAxis: {
      type: 'category', data: channels.map((r) => r.register_channel), ...AXIS,
      axisLabel: { ...AXIS.axisLabel, fontSize: 10, interval: 0, width: 66, overflow: 'break' }
    },
    yAxis: { type: 'value', max: 100, ...AXIS, axisLabel: { ...AXIS.axisLabel, formatter: (v) => v + '%' } },
    series: [
      {
        name: '购买率', type: 'bar', barMaxWidth: 10,
        itemStyle: { color: 'rgba(55,214,255,.82)' },
        data: channels.map((r) => +(N(r.purchase_rate) * 100).toFixed(2))
      },
      {
        name: '复购率', type: 'bar', barMaxWidth: 10,
        itemStyle: { color: 'rgba(50,224,179,.82)' },
        data: channels.map((r) => +(N(r.repeat_rate) * 100).toFixed(2))
      },
      {
        name: '点击→加购', type: 'bar', barMaxWidth: 10,
        itemStyle: { color: 'rgba(255,200,87,.82)' },
        data: channels.map((r) => +(N(r.click_to_cart_rate) * 100).toFixed(2))
      },
      {
        name: '加购→下单', type: 'bar', barMaxWidth: 10,
        itemStyle: { color: 'rgba(166,145,255,.82)' },
        data: channels.map((r) => +(N(r.cart_to_order_rate) * 100).toFixed(2))
      }
    ]
  });
  const purchaseRates = channels.map((r) => N(r.purchase_rate));
  const repeatRates = channels.map((r) => N(r.repeat_rate));
  document.getElementById('conclChannelConv').innerHTML =
    `各渠道购买率在 <strong>${fmtPct(Math.min(...purchaseRates))}</strong> ~ <strong>${fmtPct(Math.max(...purchaseRates))}</strong> 之间，` +
    `复购率在 <strong>${fmtPct(Math.min(...repeatRates))}</strong> ~ <strong>${fmtPct(Math.max(...repeatRates))}</strong> 之间，差异很小。` +
    `这说明该批数据的渠道结构差异主要体现在规模与 GMV 贡献，而不是单用户转化效率；拉新与渠道预算应优先看 GMV 规模与 ARPU。`;

  /* ============================== 交互：导航高亮 + 自适应 ============================== */
  const navLinks = Array.from(document.querySelectorAll('.topnav a'));
  const sections = navLinks.map((a) => document.querySelector(a.getAttribute('href'))).filter(Boolean);
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        navLinks.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === '#' + entry.target.id));
      });
    }, { rootMargin: '-30% 0px -60% 0px', threshold: 0.01 });
    sections.forEach((s) => observer.observe(s));
  }

  let resizeTimer = null;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      Object.values(charts).forEach((chart) => chart && chart.resize());
    }, 160);
  });

})();

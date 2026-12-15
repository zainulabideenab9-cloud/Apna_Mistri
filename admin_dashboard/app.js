'use strict';

(() => {
  const $ = id => document.getElementById(id);
  const paths = {
    home: 'M3 10 10.6 3a2 2 0 0 1 2.8 0L21 10v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM9 22V12h6v10',
    overview: 'M3 3h7v8H3zM14 3h7v5h-7zM3 15h7v6H3zM14 12h7v9h-7z',
    customers: 'M11 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM1 21v-1a6 6 0 0 1 12 0v1M21 8a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM16 15q6-1 6 5',
    workers: 'M2 16h20v4H2zM4 16v-3a8 8 0 0 1 5-7M20 16v-3a8 8 0 0 0-5-7M9 12V4h6v8',
    verification: 'M12 2 3 6v6a10 10 0 0 0 9 10 10 10 0 0 0 9-10V6ZM9 12l2 2 4-5',
    bookings: 'M5 4h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM7 2v4m10-4v4M3 9h18M8 13h.1m4 0h.1m4 0h.1M8 17h.1m4 0h.1m4 0h.1',
    complaints: 'M4 17a9.6 9.6 0 1 1 4 3.3L3 21Z',
    reports: 'M2 14 9 7l4 4 9-9M4 17v4m5-9v9m5-6v6m5-11v11',
    pricing: 'M12 5a3 3 0 0 0-6 0v1a4 4 0 0 0-2 7 3 3 0 0 0 2 5 3 3 0 0 0 6 1ZM12 8h5V4l2-2m-7 10h9m-9 4h5l3 4M9 9q0 3 3 3M6 18v-2M6 6v2M19 2h.5M21 12h.5M20 20h.5',
    settings: 'M10 2h4l1 2.5 2 .9 2.6-.7 2 3.5-1.7 2v3.6l1.7 2-2 3.5-2.6-.7-2 .9L14 22h-4l-1-2.5-2-.9-2.6.7-2-3.5 1.7-2v-3.6l-1.7-2 2-3.5 2.6.7 2-.9ZM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0Z',
    user: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM15 9a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM5.5 19.5a7 7 0 0 1 13 0',
    logout: 'M10 3H4v18h6m-1-9h12m-5-5 5 5-5 5',
    menu: 'M3 6h18M3 12h18M3 18h18',
    pin: 'M20 10q0 5-8 12Q4 15 4 10a8 8 0 1 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
    refresh: 'M20 10A8.5 8.5 0 0 0 5 6L3 9m0-6v6h6m-5 5a8.5 8.5 0 0 0 15 4l2-3m0 6v-6h-6',
    lock: 'M5 10h14v11H5ZM8 10V7a4 4 0 1 1 8 0v3m-4 5v2',
    phone: 'M6 3h12v18H6zM11 18h2',
    eye: 'M2 12Q12-4 22 12 12 28 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
    hide: 'M3 3l18 18M9 5q7-2 13 7l-3 4M5 8l-3 4q6 9 13 7',
    arrow: 'M4 12h16m-6-6 6 6-6 6',
    back: 'M15 6l-6 6 6 6',
    next: 'M9 6l6 6-6 6',
    activity: 'M2 12h5l3-9 4 18 3-9h5',
  };
  function svg(tag, attrs) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
    return node;
  }

  function icon(name) {
    const node = svg('svg', {viewBox:'0 0 24 24', class:'icon', 'aria-hidden':true});
    node.append(svg('path', {d:paths[name]}));
    return node;
  }

  document.querySelectorAll('.brand-slot').forEach(slot => slot.append($('brand').content.cloneNode(true)));
  document.querySelectorAll('[data-icon]').forEach(slot => slot.append(icon(slot.dataset.icon)));

  // Protect free-text descriptions as well as explicitly masked profile fields.
  const safe = value => String(value ?? '').replace(/\d(?:[\s.\u2010-\u2015-]*\d){12,}/g, '[redacted]');
  const display = value => safe(value).trim() || '—';
  const pretty = key => safe(key).replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[._-]+/g, ' ')
    .replace(/^./, c => c.toUpperCase()).replace(/^Ac /i, 'AC ');
  const valid = n => Number.isFinite(n) && n >= 0;
  const number = n => valid(n) ? n.toLocaleString('en-US', {maximumFractionDigits:2}) : '—';
  const isMap = obj => obj && typeof obj === 'object' && !Array.isArray(obj);
  const pairs = obj => Object.entries(obj || {}).filter(([, n]) => valid(n));
  const sum = obj => isMap(obj) ? pairs(obj).reduce((s, [, n]) => s + n, 0) : null;
  const groupCount = (obj, key) => isMap(obj) ? obj[key] ?? 0 : null;
  function tally(rows, key) {
    const counts = Object.create(null);
    for (const row of rows || []) {
      const label = row[key];
      if (label) counts[label] = (counts[label] || 0) + 1;
    }
    return counts;
  }

  function el(tag, cls = '', ...content) {
    const node = document.createElement(tag);
    node.className = cls;
    node.append(...content);
    return node;
  }
  function button(cls, label, click, ...children) {
    const b = el('button', cls, ...children);
    b.type = 'button';
    b.setAttribute('aria-label', label);
    b.onclick = click;
    return b;
  }
  function select(label, choices, value) {
    const s = el('select');
    s.setAttribute('aria-label', label);
    for (const [id, text] of choices) s.add(new Option(text, id));
    s.value = value;
    return s;
  }

  const pages = {
    overview:'Overview', customers:'Customers', workers:'Workers', verification:'Worker Verification',
    bookings:'Bookings', complaints:'Complaints & Support', reports:'Analytics & Reports',
    pricing:'Price Prediction', settings:'Settings',
  };
  const subtitles = {
    overview:'Overview of platform activity, verifications, and jobs',
    customers:'Registered customer accounts',
    workers:'All registered workers and their verification status',
    verification:'Review worker CNIC details (masked) and documents, then accept or reject each worker',
    bookings:'Every job from request to completion',
    complaints:'Customer and worker complaints awaiting review and resolution',
    reports:'Weekly activity, platform totals, and the event log',
    pricing:'Price model status and retraining',
    settings:'Your administrator account',
  };
  const nav = {};
  for (const [key, label] of Object.entries(pages)) {
    nav[key] = button('', label, () => navigate(key), icon(key), label, el('span','nav-count'));
    nav[key].lastChild.hidden = true;
    $('navigation').append(nav[key]);
  }

  let session = null;
  let page = 'overview';
  let revision = 0;
  let workerFilter = '', verifFilter = 'Pending', complaintFilter = '', weekStart = '', currentWeek = '';
  const compact = matchMedia('(max-width: 900px)');
  function menu(open) {
    $('sidebar').classList.toggle('open', open);
    $('sidebar').inert = compact.matches && !open;
    $('workspace').inert = open;
    $('scrim').hidden = !open;
    $('menuButton').setAttribute('aria-expanded', open);
    document.body.classList.toggle('drawer', open);
    if (open) nav[page].focus();
  }
  $('menuButton').onclick = () => menu(true);
  $('scrim').onclick = () => menu(false);
  compact.addEventListener('change', () => menu(false));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !$('scrim').hidden) {
      menu(false);
      $('menuButton').focus();
    }
  });

  async function api(action, payload = {}, token = session?.token) {
    const body = {
      request_id: 'admin-ui-' + Date.now() + '-' + Math.random().toString(16).slice(2),
      action, payload: {...payload},
    };
    if (token) body.payload.token = token;
    let result;
    try {
      const response = await fetch('/api', {
        method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body),
      });
      result = await response.json();
    } catch {
      throw new Error('Could not reach the admin bridge. Check the connection and try again.');
    }
    if (result?.success !== true) {
      const error = result?.error || {};
      if (token && session?.token === token &&
          (['INVALID_TOKEN','AUTHENTICATION_REQUIRED','FORBIDDEN'].includes(error.code) ||
          [401,403].includes(error.status))) {
        clearSession('Administrator access ended. Please sign in again.');
      }
      throw new Error(safe(error.message || error.code || 'Request failed.'));
    }
    return result.data;
  }

  function passwordVisible(show) {
    $('passwordInput').type = show ? 'text' : 'password';
    $('reveal').replaceChildren(icon(show ? 'hide' : 'eye'));
    $('reveal').setAttribute('aria-label', show ? 'Hide password' : 'Show password');
  }
  $('reveal').onclick = () => passwordVisible($('passwordInput').type === 'password');
  $('loginForm').onsubmit = async event => {
    event.preventDefault();
    if ($('signIn').disabled || session) return;
    $('signIn').disabled = true;
    $('loginMessage').textContent = 'Signing in…';
    try {
      const data = await api('auth.login', {phone:$('phoneInput').value.trim(), password:$('passwordInput').value});
      if (typeof data?.token !== 'string' || !data.token.trim()) throw new Error('Missing session token.');
      if (data.role !== 'administrator') {
        await api('auth.logout', {}, data.token).catch(() => {});
        throw new Error('An administrator account is required.');
      }
      session = {token:data.token, name:data.name, role:data.role};
      $('adminName').textContent = display(data.name) === '—' ? 'Admin User' : display(data.name);
      $('loginForm').reset();
      passwordVisible(false);
      $('loginMessage').textContent = '';
      $('loginPanel').hidden = true;
      $('dashboardPanel').hidden = false;
      navigate('overview');
    } catch (error) {
      $('loginMessage').textContent = error.message;
    } finally {
      $('signIn').disabled = false;
    }
  };
  function clearSession(message) {
    ++revision;
    session = null;
    workerFilter = complaintFilter = weekStart = currentWeek = ''; verifFilter = 'Pending';
    $('confirm').close();
    resetDialog();
    menu(false);
    $('content').replaceChildren();
    $('notice').textContent = $('updated').textContent = '';
    $('dashboardPanel').hidden = true;
    $('loginPanel').hidden = false;
    $('loginMessage').textContent = message;
    document.title = 'Sign in | Apna Mistri Admin';
    $('phoneInput').focus();
  }
  $('logoutButton').onclick = async () => {
    const old = session;
    clearSession('Signed out.');
    try { await api('auth.logout', {}, old.token); }
    catch {
      if (!session) $('loginMessage').textContent = 'Signed out locally. Server logout could not be confirmed.';
    }
  };

  const localDate = options => new Intl.DateTimeFormat('en-GB', {timeZone:'Asia/Karachi', ...options});
  const dateLabel = localDate({weekday:'long', day:'numeric', month:'long', year:'numeric'});
  const clock = localDate({hour:'numeric', minute:'2-digit', hour12:true});
  function navigate(key) {
    menu(false);
    page = key;
    weekStart = '';
    for (const [id, b] of Object.entries(nav)) {
      if (id === page) b.setAttribute('aria-current', 'page');
      else b.removeAttribute('aria-current');
    }
    $('title').textContent = page === 'overview' ? 'Dashboard' : pages[page];
    $('subtitle').textContent = subtitles[page] + ' · Lahore · ' + dateLabel.format(new Date());
    document.title = pages[page] + ' | Apna Mistri Admin';
    window.scrollTo(0, 0);
    $('title').focus({preventScroll:true});
    refresh();
  }
  $('refreshButton').onclick = () => refresh();

  // Fetch only what this view uses. A late reply cannot repopulate a different session or page.
  async function refresh(success = '') {
    if (!session) return;
    const id = ++revision;
    const data = {}, failures = [];
    const requests = [];
    function read(name, action, payload, label, list = false) {
      requests.push(api(action, payload).then(result => {
        if (list ? !Array.isArray(result) : !isMap(result)) throw new Error('Unexpected response.');
        data[name] = result;
      }).catch(error => failures.push(label + ' — ' + error.message)));
    }
    $('updated').textContent = '';
    $('notice').textContent = success;
    $('notice').className = '';
    $('content').replaceChildren(el('p', 'loading', 'Loading…'));
    $('refreshButton').disabled = true;
    $('refreshButton').hidden = page === 'settings';
    if (page !== 'settings') read('summary', 'admin.dashboard.summary', {}, 'Platform totals');
    if (['overview','bookings','reports','pricing','complaints'].includes(page)) {
      read('weekly', 'admin.reports.weekly_summary', weekStart ? {week_start:weekStart} : {}, 'Weekly report');
    }
    if (['overview','bookings','reports'].includes(page)) {
      read('events', 'admin.events.list', {limit:50}, 'Recent events', true);
    }
    if (page === 'workers' || page === 'verification' || page === 'overview') {
      read('workers', 'admin.workers.list', {limit:100}, 'Worker list', true);
    }
    if (page === 'complaints' || page === 'overview') {
      read('complaints', 'admin.complaints.list', {}, 'Complaint list', true);
    }
    await Promise.all(requests);
    if (id !== revision) return;
    $('refreshButton').disabled = false;
    if (!weekStart && data.weekly?.week_start) currentWeek = data.weekly.week_start;
    if (failures.length) {
      $('notice').className = 'error';
      $('notice').textContent = [success, ...failures].filter(Boolean).join('\n');
    } else if (page !== 'settings') {
      $('updated').textContent = 'Updated ' + clock.format(new Date());
    }
    const {summary = {}, weekly = {}, events, workers, complaints} = data;
    const pendingCount = groupCount(summary.workers_by_verification, 'Pending');
    const badge = nav.verification.lastChild;
    badge.hidden = !(pendingCount > 0);
    badge.textContent = pendingCount > 0 ? number(pendingCount) : '';
    const view = {
      overview: () => overview(summary, weekly, events, workers, complaints),
      customers: () => customers(summary),
      workers: () => workerPage(summary, workers, false),
      verification: () => workerPage(summary, workers, true),
      bookings: () => bookings(summary, weekly, events),
      complaints: () => support(summary, weekly, complaints),
      reports: () => reports(summary, weekly, events),
      pricing: () => pricing(summary, weekly),
      settings,
    };
    $('content').replaceChildren(...view[page]());
  }

  // All values are printed alongside their SVG marks, including zero counts.
  const palette = ['#0b4a34','#d9a441','#7fae8f','#c0392b','#7c4dbd','#2563eb'];
  const colors = {
    Approved:0, Completed:0, Resolved:0, Available:0, customer:0,
    Pending:1, UnderReview:1, Busy:1, worker:1,
    Accepted:2, administrator:2, Rejected:3, Cancelled:3, Open:3, Declined:4, InProgress:5,
  };
  function color(key, i) {
    return palette[Object.hasOwn(colors,key) ? colors[key] : i % palette.length];
  }
  const grid = (...items) => el('div', 'grid', ...items);
  function panel(title, subtitle, body, tool) {
    const heading = el('div', '', el('h2','',title));
    if (subtitle) heading.append(el('p','',subtitle));
    const head = el('div','panel-head', heading);
    if (tool) head.append(tool);
    return el('section','panel',head,body);
  }
  function empty(name, title, detail = '') {
    const block = el('div','empty',icon(name),el('strong','',title));
    if (detail) block.append(el('p','',detail));
    return block;
  }
  function stats(items) {
    const cards = el('div','stats');
    for (const [name, label, value, target, detail, alert] of items) {
      const tile = target ? button('stat' + (alert ? ' alert' : ''),label + ' ' + number(value), () => navigate(target))
        : el('div','stat' + (alert ? ' alert' : ''));
      tile.append(el('span','chip', icon(name)), el('span','k',label), el('div','v',number(value)));
      if (detail) tile.append(el('div','d',detail));
      cards.append(tile);
    }
    return cards;
  }
  const initials = name => display(name).split(/\s+/).slice(0,2).map(w => w[0] || '').join('').toUpperCase() || '—';
  function segFilter(choices, value, onchange) {
    const seg = el('div','seg');
    seg.setAttribute('role','tablist');
    for (const [id, text, count] of choices) {
      const b = button(id === value ? 'active' : '', text, () => onchange(id), text);
      if (count !== undefined) b.append(el('span','n',number(count)));
      seg.append(b);
    }
    return seg;
  }

  function donut(counts, caption) {
    const rows = pairs(counts).filter(([, n]) => n > 0).sort((a,b) => b[1]-a[1]);
    const total = sum(counts);
    if (!total) return empty('reports', 'No ' + caption + ' to chart');
    const ring = svg('svg', {viewBox:'0 0 120 120', 'aria-hidden':true});
    const legend = el('div','legend');
    let start = 0;
    rows.forEach(([key, n], i) => {
      const share = n / total * 100;
      const gap = rows.length === 1 ? 0 : Math.min(0.75, share * 0.1);
      ring.append(svg('circle', {
        cx:60, cy:60, r:51, fill:'none', stroke:color(key,i), 'stroke-width':15,
        pathLength:100, 'stroke-dasharray':(share-gap) + ' ' + (100-share+gap),
        'stroke-dashoffset':-start, transform:'rotate(-90 60 60)',
      }));
      start += share;
      const dot = el('i','dot');
      dot.style.backgroundColor = color(key,i);
      legend.append(el('div','key', dot, pretty(key), el('strong','',number(n)),
        el('span','', (share < 0.1 ? '<0.1' : number(Math.round(share * 10) / 10)) + '%')));
    });
    const center = el('div','center',el('strong','',number(total)),caption);
    return el('div','donut',el('div','ring',ring,center),legend);
  }

  function bars(entries, none = 'No activity to chart') {
    const rows = entries.filter(([, n]) => valid(n));
    const max = Math.max(0, ...rows.map(([, n]) => n));
    if (!max) return empty('reports', none);
    const chart = el('div','bars');
    rows.forEach(([key, n], i) => {
      const plot = svg('svg', {width:'100%',height:10,'aria-hidden':true});
      plot.append(svg('rect',{width:'100%',height:10,rx:5,fill:'#eee9da'}),
        svg('rect',{width:n/max*100+'%',height:10,rx:5,fill:color(key,i)}));
      chart.append(el('div','bar',el('span','',pretty(key)),plot,el('strong','',number(n))));
    });
    return chart;
  }

  function columns(entries) {
    const rows = entries.filter(([, n]) => valid(n));
    const max = Math.max(0, ...rows.map(([, n]) => n));
    if (!max) return empty('reports', 'No new records this week');
    const step = 10 ** Math.max(0, Math.floor(Math.log10(max / 4)));
    const tick = Math.ceil(max / (4 * step)) * step;
    const ticks = Math.ceil(max / tick);
    const chart = el('div','columns');
    const axis = el('div','axis');
    const plot = svg('svg', {width:'100%',height:'100%', 'aria-hidden':true});
    const labels = el('div','labels');
    const values = el('div','values');
    const width = 100 / rows.length;
    for (let i=0; i<=ticks; i++) {
      const y = (100 - i/ticks*100) + '%';
      const label = el('span','',(i*tick).toLocaleString('en-US',{notation:'compact',maximumFractionDigits:1}));
      label.style.top = y;
      axis.append(label);
      plot.append(svg('line',{x1:0,x2:'100%',y1:y,y2:y,stroke:'#e7dec8','stroke-dasharray': i ? '4 4':'none'}));
    }
    rows.forEach(([key,n], i) => {
      const h = n / (ticks * tick) * 100;
      const bar = svg('rect',{x:(i+.23)*width+'%',y:(100-h)+'%',width:width*.54+'%',height:h+'%',rx:7,fill:['#0b4a34','#d9a441','#7fae8f'][i % 3]});
      plot.append(bar);
      const value = el('strong','',number(n));
      value.style.bottom = h + '%';
      value.style.left = (i+.5)*width + '%';
      values.append(value);
      labels.append(el('span','',key));
    });
    chart.setAttribute('role','img');
    chart.setAttribute('aria-label',rows.map(([label,n]) => label + ' ' + number(n)).join(', '));
    chart.append(axis, plot, values, labels);
    const compactBars = bars(rows);
    compactBars.classList.add('compact-bars');
    return el('div','weekly-chart',chart,compactBars);
  }

  function shift(iso, days) {
    const date = new Date(iso + 'T00:00:00Z');
    if (!Number.isFinite(date.getTime())) return '';
    date.setUTCDate(date.getUTCDate() + days);
    return date.toISOString().slice(0,10);
  }
  function range(w) {
    const start = w.week_start;
    const end = shift(w.week_end_exclusive, -1) || shift(start,6);
    if (!start || !end) return 'Weekly report unavailable';
    const format = iso => new Date(iso).toLocaleDateString('en-GB', {day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
    return format(start) + ' – ' + format(end) + ' · UTC';
  }
  function weekControls(w) {
    const start = w.week_start || weekStart;
    if (!start) return null;
    const change = days => {
      weekStart = shift(start,days);
      if (weekStart === currentWeek) weekStart = '';
      refresh();
    };
    const prev = button('square','Previous week',() => change(-7),icon('back'));
    const next = button('square','Next week',() => change(7),icon('next'));
    next.disabled = !currentWeek || start >= currentWeek;
    return el('div','actions',prev,next);
  }
  function weeklyPanel(w) {
    const chart = columns([['Users',w.new_users],['Workers',w.new_workers],['Bookings',w.bookings_created],
      ['Ratings',w.ratings_created],['Complaints',w.complaints_created],['Subscriptions',w.subscriptions_created]]);
    return panel('Weekly activity · New records',range(w),chart,weekControls(w));
  }
  const bookingBars = w => bars([['Created',w.bookings_created],['Completed',w.bookings_completed],
    ['Cancelled',w.bookings_cancelled]],'No booking activity this week');
  const complaintBars = w => bars([['Created',w.complaints_created],['Resolved',w.complaints_resolved]],
    'No complaint activity this week');
  const byCount = counts => pairs(counts).sort((a,b) => b[1]-a[1]);
  function eventPanel(events, bookingOnly = false) {
    const counts = byCount(tally(events,'event_type')).filter(([key]) => !bookingOnly || key.startsWith('booking.'));
    const title = bookingOnly ? 'Booking events' : 'Recent activity';
    const subtitle = events?.length ? 'By type · Latest ' + events.length + ' platform events' : 'Recent platform events';
    const chart = bars(counts,'No matching events recorded');
    chart.classList.add('event-chart');
    return panel(title,subtitle,chart);
  }
  function timeline(events) {
    const items = el('div','timeline');
    for (const event of events || []) {
      const type = event.event_type || '';
      const key = {booking:'bookings',worker:'workers',complaint:'complaints',model:'pricing',user:'customers'}[type.split('.')[0]];
      const stamp = new Date(String(event.created_at).replace(' ','T').replace(/(T\d\d:\d\d:\d\d(?:\.\d+)?)$/, '$1Z'));
      const when = Number.isFinite(stamp.getTime()) ?
        localDate({day:'numeric',month:'short',year:'numeric',hour:'numeric',minute:'2-digit'}).format(stamp) : '—';
      items.append(el('div','event',el('span','badge '+(key || ''),icon(key || 'activity')),
        el('strong','',pretty(type)),el('time','',when)));
    }
    return panel('Event log','Latest activity · Lahore time',items.childElementCount ? items : empty('activity','No events recorded'));
  }

  function overview(s,w,events,workers,complaints) {
    const pending = groupCount(s.workers_by_verification,'Pending');
    const active = (groupCount(s.bookings_by_status,'Accepted') || 0) + (groupCount(s.bookings_by_status,'InProgress') || 0);
    const openComplaints = (groupCount(s.complaints_by_status,'Open') || 0) + (groupCount(s.complaints_by_status,'UnderReview') || 0);
    const queue = (workers || []).filter(x => x.verification_status === 'Pending').slice(0,4);
    const queueBody = queue.length ? table(['Worker','Trade','CNIC (masked)','Action'], queue.map(x => [
        el('div','person', el('span','avatar',initials(x.name)),
          el('div','', el('b','',display(x.name)), el('span','',pretty(x.area_id)))),
        pretty(x.service_category_id),
        /^\*+\d{4}$/.test(x.cnic_masked) ? x.cnic_masked : '—',
        button('secondary small','Review worker',() => navigate('verification'),'Review →'),
      ]), 'Worker verification queue')
      : empty('verification', workers ? 'Queue clear' : 'Worker list unavailable',
          workers ? 'No workers waiting for verification.' : '');
    const recent = (complaints || []).filter(c => c.status !== 'Resolved').slice(0,4);
    const supportBody = recent.length ? el('div','', ...recent.map(c =>
        button('mini','Open complaint #' + display(c.complaint_id), () => navigate('complaints'),
          el('span','avatar','C'),
          el('div','', el('p','',el('b','','Complaint #' + display(c.complaint_id)), ' · Booking #' + display(c.booking_id)),
            el('p','meta',display(c.description))),
          el('div','when',pill(c.status)))))
      : empty('complaints', complaints ? 'No open complaints' : 'Complaint list unavailable',
          complaints ? 'Nothing is waiting for review.' : '');
    return [
      stats([['bookings','Total Bookings',sum(s.bookings_by_status),'bookings','All bookings on the platform'],
        ['verification','Pending Worker Verifications',pending,'verification',
          pending > 0 ? 'Awaiting review — action required' : 'Queue clear — nothing waiting', pending > 0],
        ['bookings','Active Bookings',s.bookings_by_status ? active : null,'bookings','Accepted and in-progress jobs'],
        ['complaints','Open Complaints',s.complaints_by_status ? openComplaints : null,'complaints',
          openComplaints > 0 ? 'Awaiting admin review' : 'No complaints waiting', openComplaints > 0]]),
      el('div','grid main-grid',weeklyPanel(w),panel('Booking status','All bookings',donut(s.bookings_by_status,'bookings'))),
      el('div','grid main-grid',
        panel('Worker Verification Queue','Recent submissions awaiting review' + (pending !== null ? ' (' + number(pending) + ' pending)' : ''),
          queueBody, button('link-btn','View all pending',() => navigate('verification'),'View all pending →')),
        panel('Complaints & Support','Open customer and worker complaints',supportBody,
          button('link-btn','View support queue',() => navigate('complaints'),'View queue →'))),
      el('div','grid main-grid',eventPanel(events),panel('Worker verification','All worker profiles',
        donut(s.workers_by_verification,'workers'))),
      timeline(events),
    ];
  }
  function customers(s) {
    return [
      grid(panel('Account breakdown','All registered accounts',donut(s.users_by_role,'accounts')),
        panel('Customer accounts','Registered customers',el('div','highlight',icon('customers'),
          el('strong','',number(groupCount(s.users_by_role,'customer'))),'Customers'))),
      panel('Customer directory','',empty('customers','Customer records unavailable',
        'Only account totals are available to this dashboard.')),
    ];
  }
  function bookings(s,w,events) {
    return [
      grid(panel('Booking status','All bookings',donut(s.bookings_by_status,'bookings')),
        panel('Weekly bookings',range(w),bookingBars(w),weekControls(w))),
      grid(eventPanel(events,true),panel('Booking directory','',empty('bookings','Booking records unavailable',
        'The admin reports provide totals and activity, without individual booking details.'))),
    ];
  }
  function reports(s,w,events) {
    return [
      weeklyPanel(w),
      grid(panel('Booking activity',range(w),bookingBars(w)),panel('Complaint activity',range(w),complaintBars(w))),
      grid(panel('Weekly events',range(w),bars(byCount(w.events_by_type),'No events this week')),eventPanel(events)),
      el('h2','section-title','Platform totals'),
      stats([['verification','Active subscriptions',s.active_subscriptions],['activity','Event logs',s.event_logs_count],
        ['reports','Ratings',s.ratings_count],['pricing','Average rating',s.average_rating]]),
      grid(panel('Worker availability','All worker profiles',donut(s.workers_by_availability,'workers')),
        panel('Account breakdown','All registered accounts',donut(s.users_by_role,'accounts'))),
      timeline(events),
    ];
  }

  function table(headers, rows, label) {
    const t = el('table');
    t.setAttribute('aria-label',label);
    const head = t.createTHead().insertRow();
    headers.forEach(text => head.append(el('th','',text)));
    const body = t.createTBody();
    for (const cells of rows) {
      const row = body.insertRow();
      cells.forEach((value, i) => {
        const cell = row.insertCell();
        cell.dataset.label = headers[i];
        cell.append(value instanceof Node ? value : display(value));
      });
    }
    return el('div','table-wrap',t);
  }
  function pill(status) {
    const tone = ['Approved','Resolved'].includes(status) ? 'green' :
      ['Rejected','Open'].includes(status) ? 'red' : 'amber';
    return el('span','pill '+tone,pretty(status) || '—');
  }
  function workerPage(s, workers, pending) {
    const current = pending ? verifFilter : workerFilter;
    const countFor = status => (workers || []).filter(x => !status || x.verification_status === status).length;
    const filter = segFilter([['Pending','Pending',countFor('Pending')],['Approved','Approved',countFor('Approved')],
      ['Rejected','Rejected',countFor('Rejected')],['','All',countFor('')]], current, value => {
        if (pending) verifFilter = value; else workerFilter = value;
        refresh();
      });
    const rows = (workers || []).filter(x => !current || x.verification_status === current).map(x => {
      const cells = [el('div','person', el('span','avatar',initials(x.name)),
          el('div','', el('b','',display(x.name)), el('span','',pretty(x.area_id)))),
        pretty(x.service_category_id),
        /^\*+\d{4}$/.test(x.cnic_masked) ? x.cnic_masked : '—', number(x.trust_score)];
      if (pending && x.verification_status === 'Pending') {
        cells.push(display(x.experience), el('div','actions',
          button('primary small','Approve',() => verify(x,true),'Approve'),
          button('danger small','Reject',() => verify(x,false),'Reject')));
      } else if (pending) cells.push(display(x.experience), pill(x.verification_status));
      else cells.push(pretty(x.availability), pill(x.verification_status));
      return cells;
    });
    const title = pending ? 'Worker Verification' : 'Worker directory';
    const headers = ['Worker','Trade','CNIC (masked)','Trust',...(pending ? ['Experience','Decision'] : ['Availability','Status'])];
    const chart = s.workers_by_verification || (workers ? tally(workers,'verification_status') : null);
    const status = panel('Verification status',s.workers_by_verification ? 'All worker profiles' : 'Returned workers',
      chart ? donut(chart,'workers') : empty('verification','Verification totals unavailable'));
    const pendingCount = groupCount(s.workers_by_verification,'Pending') ?? countFor('Pending');
    const second = pending ?
      panel('Review queue','Pending verification',el('div','highlight',icon('verification'),
        el('strong','',number(workers || s.workers_by_verification ? pendingCount : null)),
        pendingCount > 0 ? 'Awaiting a decision' : 'Queue clear — nothing waiting')) :
      panel('Worker availability','All worker profiles',bars(byCount(s.workers_by_availability),'No availability data'));
    const body = rows.length ? table(headers,rows,title) :
      empty('workers',!workers ? 'Worker list unavailable' : current === 'Pending' ? 'Queue clear' : 'No matching workers',
        workers && current === 'Pending' ? 'No workers waiting for verification.' : '');
    const listPanel = panel(title,workers ? 'Showing ' + rows.length + ' · Up to 100 most recent matches' : '',body);
    listPanel.insertBefore(filter, listPanel.lastChild);
    return [grid(status,second),listPanel];
  }
  function support(s,w,complaints) {
    const countFor = status => (complaints || []).filter(c => !status || c.status === status).length;
    const filter = segFilter([['Open','Open',countFor('Open')],['UnderReview','Under review',countFor('UnderReview')],
      ['Resolved','Resolved',countFor('Resolved')],['','All',countFor('')]], complaintFilter, value => {
        complaintFilter = value;
        $('content').replaceChildren(...support(s,w,complaints));
      });
    const rows = (complaints || []).filter(c => !complaintFilter || c.status === complaintFilter).map(c => [
      '#' + display(c.complaint_id),'#' + display(c.booking_id),el('span','description',display(c.description)),pill(c.status),
      c.status === 'Resolved' ? pretty(c.decision) : button('primary small','Resolve',() => resolveComplaint(c),'Resolve'),
    ]);
    const chart = s.complaints_by_status || tally(complaints,'status');
    return [
      grid(panel('Complaints by status','All complaints',donut(chart,'complaints')),
        panel('Weekly support activity',range(w),complaintBars(w),weekControls(w))),
      (() => { const p = panel('Support queue','',rows.length ? table(['Complaint','Booking','Description','Status','Resolution'],rows,'Complaints') :
        empty('complaints',complaints ? 'No matching complaints' : 'Complaint list unavailable'));
        p.insertBefore(filter, p.lastChild); return p; })(),
    ];
  }

  function pricing(s,w) {
    // The supplied summaries have a survey count but no prices. Accept only explicit monetary fields.
    const amounts = [];
    for (const [scope, source] of [['Overall',s],['This week',w]]) {
      for (const [key, value] of pairs(source)) {
        if (/^(?:(?:min|max|mean|avg|average|median|predicted|quoted|estimated)_)?price(?:_pkr)?$|^estimated_(min|max)_pkr$/.test(key)) {
          amounts.push([scope + ' · ' + pretty(key.replace(/_pkr$/,'')),value]);
        }
      }
      for (const [category, amount] of pairs(source.average_price_by_category_pkr)) {
        amounts.push([scope + ' · ' + pretty(category), amount]);
      }
    }
    const model = el('div','model',
      el('p','','Survey records',el('strong','',number(s.survey_rates_count))),
      el('p','','The server checks whether enough eligible survey data is available for training.'),
      button('primary','Retrain model',retrain,icon('refresh'),'Retrain model'));
    return [grid(panel('Service prices',amounts.length ? 'Amounts in PKR' : '',amounts.length ? bars(amounts, 'No positive price amounts') :
      empty('pricing','No price data available','The current summaries do not include service prices.')),
      panel('Price model','',model))];
  }
  function settings() {
    const details = el('dl','details',el('dt','','Name'),el('dd','',display(session.name)),
      el('dt','','Role'),el('dd','',pretty(session.role)));
    return [grid(panel('Current account','Signed-in administrator',details),
      panel('Platform settings','',empty('settings','Settings unavailable','The dashboard has no access to platform preferences.')))];
  }

  // Use one modal for every write. Disable duplicate submissions until the dispatcher replies.
  const dialog = $('confirm');
  function resetDialog() {
    $('actionForm').onsubmit = null;
    for (const key of ['dialogDetail','dialogTitle','inputs','actionError']) $(key).replaceChildren();
  }
  function ask({title, detail, label, fields = [], danger = false, run}) {
    resetDialog();
    const owner = session;
    const submit = $('submitAction'), cancel = $('cancel');
    $('dialogTitle').textContent = title;
    $('dialogDetail').textContent = safe(detail);
    $('inputs').append(...fields);
    submit.textContent = label;
    submit.className = danger ? 'danger' : 'primary';
    submit.disabled = cancel.disabled = false;
    cancel.onclick = () => dialog.close();
    dialog.oncancel = event => { if (submit.disabled) event.preventDefault(); };
    $('actionForm').onsubmit = async event => {
      event.preventDefault();
      if (submit.disabled || session !== owner) return;
      submit.disabled = cancel.disabled = true;
      submit.textContent = 'Working…';
      $('actionError').textContent = '';
      try {
        const message = await run();
        if (session !== owner) return;
        dialog.close();
        resetDialog();
        refresh(message);
      } catch (error) {
        if (session !== owner) return;
        $('actionError').textContent = error.message;
        submit.disabled = cancel.disabled = false;
        submit.textContent = label;
      }
    };
    dialog.showModal();
  }
  function verify(worker, approve) {
    const reason = el('textarea');
    reason.required = true;
    reason.maxLength = 500;
    const label = approve ? 'Approve' : 'Reject';
    ask({
      title:label + ' worker?', label, danger:!approve,
      detail:display(worker.name) + ' · Worker #' + display(worker.user_id),
      fields:approve ? [] : [el('label','','Rejection reason',reason)],
      run:async () => {
        const payload = {worker_user_id:worker.user_id};
        if (approve) await api('admin.workers.approve',payload);
        else {
          if (!reason.value.trim()) throw new Error('Enter a rejection reason.');
          await api('admin.workers.reject',{...payload,reason:reason.value.trim()});
        }
        return approve ? 'Worker approved.' : 'Worker rejected.';
      },
    });
  }
  function resolveComplaint(c) {
    const decision = select('Decision',[['','Choose a decision'],['Upheld','Upheld'],['NotUpheld','Not upheld']],'');
    decision.required = true;
    const note = el('textarea');
    note.maxLength = 2000;
    ask({
      title:'Resolve complaint #' + display(c.complaint_id), detail:c.description, label:'Resolve',
      fields:[el('label','','Decision',decision),el('label','','Resolution note (optional)',note)],
      run:async () => {
        await api('admin.complaints.resolve',{complaint_id:c.complaint_id,decision:decision.value,resolution_note:note.value.trim()});
        return 'Complaint resolved.';
      },
    });
  }
  function retrain() {
    ask({
      title:'Retrain price model?', label:'Retrain model',
      detail:'This will train the model using eligible survey records. It may take a moment.',
      run:async () => {
        const result = await api('admin.model.retrain');
        const summary = ['Model retrained.'];
        if (valid(result?.rows)) summary.push(number(result.rows) + ' training rows.');
        if (valid(result?.mae_pkr)) summary.push('Mean absolute error of PKR ' + number(result.mae_pkr) + '.');
        return summary.join(' ');
      },
    });
  }
})();

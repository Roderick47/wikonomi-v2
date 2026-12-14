let atmMode = false, atmGroup = null, atmStatus = '', atmRun = 0;
const atmButton = document.getElementById('map-atm-filter');
const atmNearest = document.getElementById('atm-nearest');
const bankColors = {'BSP':'#147344','Kina Bank':'#8c247b','Westpac':'#b21930','ANZ':'#0066a0'};
const atmLabels = {working:'Working', offline:'Out of service', unknown:'Unknown',
    available:'Available', empty:'No cash'};

function atmPopup(site) {
    const card = document.createElement('div');
    card.className = 'atm-card';
    const heading = document.createElement('strong');
    heading.textContent = site.bank === 'Unknown' ? 'ATM · Bank unknown' : site.bank + ' ATM';
    card.append(heading);
    const detail = document.createElement('div');
    detail.textContent = [site.label && site.label.toLowerCase() !== site.bank.toLowerCase() ? site.label : '',
        site.host ? 'Approximate bank location' : '', site.distance || ''].filter(Boolean).join(' · ');
    card.append(detail);
    const info = document.createElement('div');
    info.setAttribute('role', 'status');
    card.append(info);
    function refresh() {
        const r = site.report;
        const fresh = r && Date.parse(r.expires) > Date.now();
        const time = r ? new Date(r.reported).toLocaleString('en-GB', {
            day:'numeric', month:'short', year:'numeric', hour:'2-digit', minute:'2-digit',
            timeZone:'Pacific/Port_Moresby'}) + ' PNG' : '';
        info.textContent = fresh ? 'Service: ' + atmLabels[r.service] + ' · Cash: ' + atmLabels[r.cash] +
            '\nLast reported ' + time : 'Service and cash unknown' +
            (r ? '\nExpired · Last reported ' + time : '\nNo community reports yet');
    }
    refresh();
    const directions = document.createElement('a');
    directions.href = 'https://www.google.com/maps/dir/?api=1&destination=' + site.lat + ',' + site.lng;
    directions.target = '_blank';
    directions.rel = 'noopener noreferrer';
    directions.textContent = 'Directions in Google Maps ↗';
    card.append(directions);
    {% if user.is_authenticated %}
    const form = document.createElement('form');
    form.innerHTML = '<label>Service <select name="service"><option value="unknown">Unknown</option><option value="working">Working</option><option value="offline">Out of service</option></select></label>' +
        '<label>Cash <select name="cash"><option value="unknown">Unknown</option><option value="available">Available</option><option value="empty">No cash</option></select></label>' +
        '<button type="submit">Report current status</button><span role="status"></span>';
    const {service, cash} = form.elements;
    service.onchange = () => {
        cash.disabled = service.value === 'offline';
        if (cash.disabled) cash.value = 'unknown';
    };
    form.onsubmit = async event => {
        event.preventDefault();
        const msg = form.querySelector('span'), submit = form.querySelector('button');
        submit.disabled = true;
        msg.textContent = 'Saving…';
        try {
            const res = await fetch("{% url 'atm_map' %}", {method:'POST',
                headers:{'X-CSRFToken':'{{ csrf_token }}'},
                body:new URLSearchParams({id:site.id,service:service.value,cash:cash.value})});
            const data = await res.json();
            if (!res.ok) { msg.textContent = data.error || 'Could not save.'; return; }
            site.report = data.report;
            refresh();
            msg.textContent = 'Thanks! Report saved.';
        } catch { msg.textContent = 'Could not save. Refresh and try again.'; }
        finally { submit.disabled = false; }
    };
    card.append(form);
    {% else %}
    const login = document.createElement('a');
    login.href = '/users/login/?next=' + encodeURIComponent(location.pathname + '?map=atms');
    login.textContent = 'Sign in to report cash or service';
    card.append(login);
    {% endif %}
    // Refresh observations when reopening a pin on a long-lived map.
    if (Date.now() - site.loadedAt > 30000) {
        const previous = site.report;
        fetch("{% url 'atm_map' %}", {cache:'no-store'}).then(r => r.json()).then(data => {
            const current = data.locations.find(row => row.id === site.id);
            if (current && previous === site.report) {
                site.report = current.report;
                site.loadedAt = Date.now();
                refresh();
            }
        }).catch(() => {});
    }
    const expiry = setInterval(() => {
        if (!card.isConnected) clearInterval(expiry);
        else refresh();
    }, 15000);
    return card;
}

function leaveATM() {
    if (!atmMode) return;
    atmMode = false;
    atmRun++;
    if (atmGroup && mapInstance) mapInstance.removeLayer(atmGroup);
    atmGroup = null;
    atmButton.setAttribute('aria-pressed','false');
    atmNearest.hidden = true;
    document.getElementById('price-near-control').hidden = false;
    document.getElementById('atm-help').hidden = true;
}

async function showATMs() {
    if (!mapInstance || !atmButton) return;
    setBusinessMapMode(false);
    const run = ++atmRun;
    atmMode = true;
    atmButton.setAttribute('aria-pressed','true');
    document.getElementById('price-near-control').hidden = true;
    atmNearest.hidden = false;
    atmNearest.disabled = true;
    document.getElementById('map-heading').textContent = 'Find an ATM';
    document.getElementById('map-price-help').hidden = true;
    document.getElementById('atm-help').hidden = false;
    mapInstance.removeLayer(mapClusterGroup);
    mapInstance.invalidateSize();
    atmStatus = 'Loading ATMs…';
    updateMapStatus();
    try {
        const response = await fetch("{% url 'atm_map' %}", {cache:'no-store'});
        if (!response.ok) throw Error();
        const {locations} = await response.json();
        if (run !== atmRun) return;
        const group = atmGroup = L.markerClusterGroup({maxClusterRadius:35,
            showCoverageOnHover:false, spiderfyDistanceMultiplier:2.2,
            iconCreateFunction:c => L.divIcon({className:'wk-map-cluster',iconSize:[54,40],
                html:'<strong>' + c.getChildCount() + '</strong> ATMs'})});
        const markers = locations.map(site => {
            site.loadedAt = Date.now();
            const code = site.bank === 'Unknown' ? 'ATM' : site.bank.replace(' Bank','');
            const marker = L.marker([site.lat,site.lng],{title:code + ' · ' + site.label,
                icon:L.divIcon({className:'atm-pin',iconSize:[60,28],
                    html:'<b style="background:' + (bankColors[site.bank] || '#334155') + '">' + code + '</b>'})});
            marker.bindPopup(() => atmPopup(site), {minWidth:206, maxWidth:240,
                maxHeight:Math.max(115,mapInstance.getSize().y-85)});
            group.addLayer(marker);
            return {site,marker};
        });
        group.addTo(mapInstance);
        atmStatus = markers.length + ' mapped ATM sites';
        updateMapStatus();
        if (!markers.some(m => mapInstance.getBounds().contains(m.marker.getLatLng()))) fitAllPrices();
        atmNearest.disabled = !markers.length || !navigator.geolocation;
        atmNearest.onclick = () => {
            atmNearest.disabled = true;
            atmStatus = 'Finding your location…';
            updateMapStatus();
            navigator.geolocation.getCurrentPosition(({coords}) => {
                if (run !== atmRun) return;
                atmNearest.disabled = false;
                const here = L.latLng(coords.latitude,coords.longitude);
                const distance = m => here.distanceTo(m.marker.getLatLng());
                const best = markers.reduce((a,b) => distance(a) <= distance(b) ? a : b);
                const meters = distance(best);
                best.site.distance = (meters < 1000 ? Math.round(meters) + ' m' :
                    (meters/1000).toFixed(1) + ' km') + ' straight-line distance';
                atmStatus = 'Nearest mapped ATM · ' + best.site.distance;
                updateMapStatus();
                mapInstance.closePopup();
                group.zoomToShowLayer(best.marker, () => {
                    if (run === atmRun) best.marker.openPopup();
                });
            }, () => {
                if (run !== atmRun) return;
                atmNearest.disabled = false;
                atmStatus = 'Location unavailable. Allow location access or choose a pin.';
                updateMapStatus();
            }, {timeout:12000,maximumAge:60000,enableHighAccuracy:true});
        };
    } catch {
        if (run !== atmRun) return;
        atmStatus = 'ATMs unavailable. Toggle off and on to retry.';
        updateMapStatus();
    }
}

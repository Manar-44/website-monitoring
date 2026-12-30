let seenAlerts = null;
let refreshing = false;
let advancedFeatures = false;
let aiBusy = false;

const message = document.getElementById("message");


async function api(path, method = "GET", body = null) {
    const options = { method: method };

    if (body !== null) {
        options.headers = {"Content-Type": "application/json"};
        options.body = JSON.stringify(body);
    }

    const response = await fetch(path, options);

    if (!response.ok) {
        const error = await response.json();

        throw new Error(
            typeof error.detail === "string"
                ? error.detail
                : "Request failed"
        );
    }

    if (response.status === 204) {
        return null;
    }

    return response.json();
}


function addCell(row, value) {
    const cell = row.insertCell();
    cell.textContent = value;

    return cell;
}


function makeButton(text, action, className = "") {
    const button = document.createElement("button");

    button.textContent = text;
    button.className = className;
    button.onclick = action;

    return button;
}


async function runAction(action) {
    try {
        await action();
        message.textContent = "Operation successful";
        await refresh();
    } catch (error) {
        message.textContent = error.message;
    }
}


async function refresh() {
    if (refreshing) {
        return;
    }

    refreshing = true;

    try {
        const websites = await api("/websites/");
        const incidents = await api("/incidents");
        const notifications = await api("/notifications");

        const stats = await Promise.all(
            websites.map(website =>
                api(`/websites/${website.id}/stats`)
            )
        );

        document.getElementById("total").textContent =
            websites.length;

        document.getElementById("up").textContent =
            websites.filter(w => w.status === "UP").length;

        document.getElementById("down").textContent =
            websites.filter(w => w.status === "DOWN").length;

        const websiteList = document.getElementById("website-list");
        websiteList.replaceChildren();

        websites.forEach((website, index) => {
            const row = websiteList.insertRow();
            const data = stats[index];

            addCell(row, website.name);
            addCell(row, website.url);

            const status = addCell(row, website.status);
            status.className = "status-" + website.status.toLowerCase();

            addCell(row, data.uptime_pct === null
                ? "N/A"
                : data.uptime_pct + "%");

            addCell(row, data.last_response_ms === null
                ? "N/A"
                : data.last_response_ms + " ms");

            const actions = row.insertCell();

            actions.appendChild(makeButton("Edit", () => {
                const name = prompt("New name:", website.name);

                if (name) {
                    runAction(() => api(
                        `/websites/${website.id}`,
                        "PATCH",
                        {name: name}
                    ));
                }
            }));

            actions.appendChild(makeButton("Delete", () => {
                if (confirm("Delete this website and its history?")) {
                    runAction(() => api(
                        `/websites/${website.id}`, "DELETE"
                    ));
                }
            }, "danger"));
        });

        const incidentList = document.getElementById("incident-list");
        incidentList.replaceChildren();

        incidents.forEach(incident => {
            const row = incidentList.insertRow();

            const website = websites.find(
                w => w.id === incident.website_id
            );

            const ended = incident.ended_at;
            const end = ended || Date.now() / 1000;

            addCell(row, website ? website.name : "Unknown");

            addCell(row,
                new Date(incident.started_at * 1000).toLocaleString()
            );

            addCell(row, ended ? "Resolved" : "Ongoing");

            addCell(row,
                Math.round(end - incident.started_at) + " sec"
            );

            addCell(row, incident.reason);

            const actions = row.insertCell();

            if (advancedFeatures) {
                actions.appendChild(makeButton(
                    "Explain",
                    () => explainIncident(incident.id)
                ));
            }
        });

        showNotifications(notifications);

    } catch (error) {
        message.textContent = error.message;
    } finally {
        refreshing = false;
    }
}


function showNotifications(notifications) {
    const list = document.getElementById("notifications");
    list.replaceChildren();

    const firstLoad = seenAlerts === null;

    if (firstLoad) {
        seenAlerts = new Set();
    }

    for (const item of notifications) {
        const li = document.createElement("li");

        const date = new Date(
            item.timestamp * 1000
        ).toLocaleString();

        li.textContent = `${item.message} — ${date}`;
        list.appendChild(li);

        if (!firstLoad && !seenAlerts.has(item.id)) {
            if ("Notification" in window &&
                Notification.permission === "granted") {
                try {
                    new Notification(item.message);
                } catch (error) {
                    console.log("Browser notification unavailable");
                }
            }
        }

        seenAlerts.add(item.id);
    }
}


document.getElementById("enable-alerts").onclick = async () => {
    if ("Notification" in window) {
        const permission = await Notification.requestPermission();
        message.textContent = "Browser permission: " + permission;
    } else {
        message.textContent = "Browser notifications unavailable";
    }
};


document.getElementById("website-form")
    .addEventListener("submit", async event => {

        event.preventDefault();

        const name = document.getElementById("name").value;
        const url = document.getElementById("url").value;

        await runAction(async () => {
            await api("/websites/", "POST", {
                name: name,
                url: url
            });

            event.target.reset();
        });
    });


refresh();
setInterval(refresh, 10000);
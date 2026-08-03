

document.addEventListener("DOMContentLoaded", () => {
    // Global API fetch interceptor for 401 Unauthorized
    const originalFetch = window.fetch;
    window.fetch = async function(...args) {
        try {
            const response = await originalFetch(...args);
            if (response.status === 401) {
                localStorage.removeItem("erp_user");
                window.location.href = "/erp/login.html";
            }
            return response;
        } catch (err) {
            console.error("Global fetch error:", err);
            throw err;
        }
    };


    const C = {
        bordo: "#a51c23", bordoLight: "#c5373e", bordoDark: "#7e151a",
        anthracite: "#212224", green: "#0d9668", amber: "#c77d0a",
        plum: "#7844a8", rose: "#c43a4e", teal: "#0e7e8c", muted: "#8b8e95"
    };

    const charts = {};


    window.dbChartsData = null;

    async function loadSalesOrders() {
        try {
            const response = await fetch("/api/sales-orders");
            const orders = await response.json();
            
            const salesTableBody = document.querySelector("#section-sales .custom-table tbody");
            if (!salesTableBody) return;
            
            salesTableBody.innerHTML = "";
            
            let totalCount = orders.length;
            let shippedCount = 0;
            let pendingCount = 0;
            let returnCount = 0;
            
            orders.forEach(order => {
                let badgeClass = "badge-warning";
                const status = order.status;
                if (status === "Teslim Edildi") {
                    badgeClass = "badge-success";
                    shippedCount++;
                } else if (status === "Sevkiyatta" || status === "Üretimde") {
                    badgeClass = "badge-info";
                    pendingCount++;
                } else if (status === "İptal" || status === "İade") {
                    badgeClass = "badge-danger";
                    returnCount++;
                } else {
                    badgeClass = "badge-warning"; // Hazırlanıyor
                    pendingCount++;
                }
                
                let formattedShip = order.ship_date;
                if (order.ship_date) {
                    const parts = order.ship_date.split("-");
                    if (parts.length === 3) {
                        formattedShip = `${parts[2]}.${parts[1]}.${parts[0]}`;
                    }
                }
                
                const formattedAmount = "₺" + Number(order.total_amount).toLocaleString('tr-TR', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
                
                const newRow = document.createElement("tr");
                newRow.innerHTML = `
                    <td><strong>${order.order_no}</strong></td>
                    <td>${order.customer_name}</td>
                    <td>${order.product_name}</td>
                    <td>${Number(order.quantity).toLocaleString('tr-TR')} m²</td>
                    <td>${formattedAmount}</td>
                    <td>${formattedShip}</td>
                    <td><span class="badge ${badgeClass}">${status}</span></td>
                `;
                salesTableBody.appendChild(newRow);
            });
            
            const totalValEl = document.getElementById("sales-stat-total");
            const totalChgEl = document.getElementById("sales-stat-total-change");
            const shippedValEl = document.getElementById("sales-stat-shipped");
            const shippedChgEl = document.getElementById("sales-stat-shipped-change");
            const pendingValEl = document.getElementById("sales-stat-pending");
            const pendingChgEl = document.getElementById("sales-stat-pending-change");
            const returnsValEl = document.getElementById("sales-stat-returns");
            const returnsChgEl = document.getElementById("sales-stat-returns-change");
            
            if (totalValEl) totalValEl.textContent = totalCount;
            if (shippedValEl) shippedValEl.textContent = shippedCount;
            if (pendingValEl) pendingValEl.textContent = pendingCount;
            if (returnsValEl) returnsValEl.textContent = returnCount;
            
            const shippedRatio = totalCount > 0 ? ((shippedCount / totalCount) * 100).toFixed(1) : "0.0";
            const returnRatio = totalCount > 0 ? ((returnCount / totalCount) * 100).toFixed(1) : "0.0";
            
            if (shippedChgEl) shippedChgEl.innerHTML = `<i class="fas fa-check-circle"></i> %${shippedRatio} oran`;
            if (returnsChgEl) returnsChgEl.textContent = `%${returnRatio} iade oranı`;
            if (pendingChgEl) pendingChgEl.innerHTML = `<i class="fas fa-clock"></i> Aktif sevk bekleyen`;
            if (totalChgEl) totalChgEl.innerHTML = `<i class="fas fa-arrow-trend-up"></i> Toplam sipariş hacmi`;
            
        } catch (err) {
            console.error("Sales orders yüklenirken hata:", err);
        }
    }

    async function loadHREmployees() {
        try {
            const response = await fetch("/api/hr");
            const employees = await response.json();
            const hrTableBody = document.querySelector("#section-hr .custom-table tbody");
            if (!hrTableBody) return;
            hrTableBody.innerHTML = "";

            employees.forEach(emp => {
                const initial = ((emp.first_name || 'A').charAt(0) + (emp.last_name || 'B').charAt(0)).toUpperCase();
                const colors = ["bg-blue", "bg-purple", "bg-green", "bg-orange", "bg-red"];
                const randColor = colors[emp.id % colors.length];
                const formattedDate = emp.hire_date ? emp.hire_date.split('-').reverse().join('.') : '-';
                const formattedSalary = "₺" + Number(emp.salary).toLocaleString('tr-TR', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
                
                let statusBadge = "badge-success";
                if (emp.status === "İzinli") statusBadge = "badge-warning";
                else if (emp.status === "Ayrıldı") statusBadge = "badge-danger";

                const newRow = document.createElement("tr");
                newRow.innerHTML = `
                    <td>
                        <div class="user-cell">
                            <div class="avatar-sm ${randColor}">${initial}</div>
                            <div>
                                <strong>${emp.first_name} ${emp.last_name}</strong>
                                <span style="display:block; font-size:11px; color:var(--text-muted);">${emp.email}</span>
                            </div>
                        </div>
                    </td>
                    <td>
                        <div style="font-size: 11px;">
                            <strong>TC:</strong> ${emp.tc_no}<br>
                            <strong>Tel:</strong> ${emp.phone || '-'}
                        </div>
                    </td>
                    <td style="font-size: 11px;">${emp.address || '-'}</td>
                    <td>${emp.department || '-'}</td>
                    <td>${emp.position || '-'}</td>
                    <td>${formattedDate}</td>
                    <td>${formattedSalary}</td>
                    <td><span class="badge ${statusBadge}">${emp.status}</span></td>
                `;
                hrTableBody.appendChild(newRow);
            });

            // Update stats card for HR
            const hrStats = document.querySelectorAll("#section-hr .stat-value");
            if (hrStats.length > 0) {
                hrStats[0].textContent = employees.length;
            }
        } catch (err) {
            console.error("İK personelleri yüklenirken hata:", err);
        }
    }

    async function loadPurchasingRequests() {
        try {
            const response = await fetch("/api/purchasing");
            const requests = await response.json();
            const purTableBody = document.querySelector("#section-purchasing .custom-table tbody");
            if (!purTableBody) return;
            purTableBody.innerHTML = "";

            let pendingCount = 0;
            let approvedCount = 0;

            requests.forEach(req => {
                const formattedAmount = "₺" + Number(req.estimated_amount).toLocaleString('tr-TR', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
                let statusBadge = "badge-warning";
                if (req.status === "Onaylandı") {
                    statusBadge = "badge-success";
                    approvedCount++;
                } else if (req.status === "Reddedildi") {
                    statusBadge = "badge-danger";
                } else {
                    pendingCount++;
                }

                const newRow = document.createElement("tr");
                newRow.innerHTML = `
                    <td><strong>${req.request_no}</strong></td>
                    <td>${req.supplier}</td>
                    <td>${req.material}</td>
                    <td>${req.quantity}</td>
                    <td>${formattedAmount}</td>
                    <td>${req.created_date || '-'}</td>
                    <td><span class="badge ${statusBadge}">${req.status}</span></td>
                `;
                purTableBody.appendChild(newRow);
            });

            const purStats = document.querySelectorAll("#section-purchasing .stat-value");
            if (purStats.length >= 3) {
                purStats[0].textContent = requests.length;
                purStats[1].textContent = pendingCount;
                purStats[2].textContent = approvedCount;
            }
        } catch (err) {
            console.error("Satın alma talepleri yüklenirken hata:", err);
        }
    }

    async function loadProductionOrders() {
        try {
            const response = await fetch("/api/production");
            const orders = await response.json();
            const prodTableBody = document.querySelector("#section-production .custom-table tbody");
            if (!prodTableBody) return;
            prodTableBody.innerHTML = "";

            let activeCount = 0;
            let completedCount = 0;

            orders.forEach(ord => {
                let statusBadge = "badge-warning";
                if (ord.status === "Tamamlandı") {
                    statusBadge = "badge-success";
                    completedCount++;
                } else if (ord.status === "Üretimde") {
                    statusBadge = "badge-info";
                    activeCount++;
                } else if (ord.status === "Malzeme Bekleniyor") {
                    statusBadge = "badge-danger";
                }

                const progressColor = ord.progress > 75 ? "" : ord.progress > 30 ? "bg-orange" : "bg-danger";
                const formattedDate = ord.start_date ? ord.start_date.split('-').reverse().join('.') : '-';

                const newRow = document.createElement("tr");
                newRow.innerHTML = `
                    <td><strong>${ord.order_no}</strong></td>
                    <td>${ord.product_name}</td>
                    <td>${ord.production_line}</td>
                    <td>${Number(ord.target_quantity).toLocaleString('tr-TR')} m²</td>
                    <td>${formattedDate}</td>
                    <td>
                        <div class="progress-bar-wrap">
                            <div class="progress-bar-fill ${progressColor}" style="width:${ord.progress}%">${ord.progress}%</div>
                        </div>
                    </td>
                    <td><span class="badge ${statusBadge}">${ord.status}</span></td>
                `;
                prodTableBody.appendChild(newRow);
            });

            const prodStats = document.querySelectorAll("#section-production .stat-value");
            if (prodStats.length >= 3) {
                prodStats[0].textContent = activeCount;
                prodStats[2].textContent = completedCount;
            }
        } catch (err) {
            console.error("Üretim iş emirleri yüklenirken hata:", err);
        }
    }

    async function loadFinanceInvoices() {
        try {
            const response = await fetch("/api/finance");
            const invoices = await response.json();
            const finTableBody = document.querySelector("#section-finance .custom-table tbody");
            if (!finTableBody) return;
            finTableBody.innerHTML = "";

            let totalIncome = 0;
            let totalExpense = 0;

            invoices.forEach(inv => {
                const formattedAmount = "₺" + Number(inv.amount).toLocaleString('tr-TR', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
                let statusBadge = "badge-warning";
                if (inv.status === "Ödendi") statusBadge = "badge-success";
                else if (inv.status === "Gecikmiş") statusBadge = "badge-danger";

                if (inv.invoice_type === "Satış Faturası") {
                    totalIncome += parseFloat(inv.amount);
                } else if (inv.invoice_type === "Alış Faturası") {
                    totalExpense += parseFloat(inv.amount);
                }

                const newRow = document.createElement("tr");
                newRow.innerHTML = `
                    <td><strong>${inv.invoice_no}</strong></td>
                    <td>${inv.customer_name}</td>
                    <td>${inv.invoice_type}</td>
                    <td>${formattedAmount}</td>
                    <td>${inv.due_date ? inv.due_date.split('-').reverse().join('.') : '-'}</td>
                    <td><span class="badge ${statusBadge}">${inv.status}</span></td>
                `;
                finTableBody.appendChild(newRow);
            });

            const finStats = document.querySelectorAll("#section-finance .stat-value");
            if (finStats.length >= 2) {
                finStats[0].textContent = "₺" + Math.round(totalIncome).toLocaleString('tr-TR');
                finStats[1].textContent = "₺" + Math.round(totalExpense).toLocaleString('tr-TR');
            }
        } catch (err) {
            console.error("Faturalar yüklenirken hata:", err);
        }
    }

    async function loadQualityNcrs() {
        try {
            const response = await fetch("/api/quality");
            const ncrs = await response.json();
            const qualTableBody = document.querySelector("#section-quality .custom-table tbody");
            if (!qualTableBody) return;
            qualTableBody.innerHTML = "";

            ncrs.forEach(ncr => {
                let statusBadge = "badge-warning";
                if (ncr.status === "Kapatıldı") statusBadge = "badge-success";

                let levelBadge = "badge-info";
                if (ncr.nonconformity_level === "Kritik") levelBadge = "badge-danger";
                else if (ncr.nonconformity_level === "Majör") levelBadge = "badge-warning";

                const newRow = document.createElement("tr");
                newRow.innerHTML = `
                    <td><strong>${ncr.ncr_no}</strong></td>
                    <td>${ncr.target_line}</td>
                    <td>${ncr.audit_type}</td>
                    <td><span class="badge ${levelBadge}">${ncr.nonconformity_level}</span></td>
                    <td>${ncr.responsible_person}</td>
                    <td style="max-width: 250px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${ncr.description}">${ncr.description || '-'}</td>
                    <td><span class="badge ${statusBadge}">${ncr.status}</span></td>
                `;
                qualTableBody.appendChild(newRow);
            });
        } catch (err) {
            console.error("NCR kalite raporları yüklenirken hata:", err);
        }
    }

    async function loadProjects() {
        try {
            const response = await fetch("/api/projects");
            const projects = await response.json();
            const projTableBody = document.querySelector("#section-projects .custom-table tbody");
            if (!projTableBody) return;
            projTableBody.innerHTML = "";

            projects.forEach(p => {
                let statusBadge = "badge-warning";
                if (p.status === "Tamamlandı") statusBadge = "badge-success";
                else if (p.status === "Yapılıyor") statusBadge = "badge-info";

                let priorityBadge = "badge-secondary";
                if (p.priority === "Yüksek") priorityBadge = "badge-danger";
                else if (p.priority === "Orta") priorityBadge = "badge-warning";

                const formattedStart = p.start_date ? p.start_date.split('-').reverse().join('.') : '-';
                const formattedEnd = p.end_date ? p.end_date.split('-').reverse().join('.') : '-';

                const newRow = document.createElement("tr");
                newRow.innerHTML = `
                    <td><strong>${p.project_name}</strong></td>
                    <td><span class="badge ${priorityBadge}">${p.priority}</span></td>
                    <td>${p.assignee}</td>
                    <td>${formattedStart} - ${formattedEnd}</td>
                    <td style="max-width: 250px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${p.description}">${p.description || '-'}</td>
                    <td><span class="badge ${statusBadge}">${p.status}</span></td>
                `;
                projTableBody.appendChild(newRow);
            });
        } catch (err) {
            console.error("Projeler yüklenirken hata:", err);
        }
    }

    async function loadDashboardData() {
        try {
            const statsRes = await fetch("/api/dashboard/stats");
            const stats = await statsRes.json();

            if (stats && !stats.error) {
                if (stats.ciro) {
                    const valEl = document.getElementById("stat-ciro-val");
                    const chgEl = document.getElementById("stat-ciro-change");
                    if (valEl) valEl.textContent = stats.ciro.stat_value;
                    if (chgEl) {
                        const arrow = stats.ciro.stat_change_type === "positive" ? '<i class="fas fa-arrow-trend-up"></i> ' : '';
                        chgEl.className = `stat-change ${stats.ciro.stat_change_type}`;
                        chgEl.innerHTML = arrow + stats.ciro.stat_change;
                    }
                }
                if (stats.miktar) {
                    const valEl = document.getElementById("stat-miktar-val");
                    const chgEl = document.getElementById("stat-miktar-change");
                    if (valEl) valEl.textContent = stats.miktar.stat_value;
                    if (chgEl) {
                        const arrow = stats.miktar.stat_change_type === "positive" ? '<i class="fas fa-arrow-trend-up"></i> ' : '';
                        chgEl.className = `stat-change ${stats.miktar.stat_change_type}`;
                        chgEl.innerHTML = arrow + stats.miktar.stat_change;
                    }
                }
                if (stats.kategori) {
                    const valEl = document.getElementById("stat-kategori-val");
                    const chgEl = document.getElementById("stat-kategori-change");
                    if (valEl) valEl.textContent = stats.kategori.stat_value;
                    if (chgEl) {
                        chgEl.className = `stat-change ${stats.kategori.stat_change_type}`;
                        chgEl.textContent = stats.kategori.stat_change;
                    }
                }
                if (stats.urun) {
                    const valEl = document.getElementById("stat-urun-val");
                    const chgEl = document.getElementById("stat-urun-change");
                    if (valEl) valEl.textContent = stats.urun.stat_value;
                    if (chgEl) {
                        chgEl.className = `stat-change ${stats.urun.stat_change_type}`;
                        chgEl.textContent = stats.urun.stat_change;
                    }
                }
            }

            const chartsRes = await fetch("/api/dashboard/charts");
            window.dbChartsData = await chartsRes.json();

            initCharts();
            await loadSalesOrders();
        } catch (err) {
            console.error("Dashboard verileri yüklenirken hata oluştu:", err);
            initCharts();
            await loadSalesOrders();
        }
    }

    const preloader = document.getElementById("preloader");
    if (preloader) {
        setTimeout(() => { preloader.classList.add("hidden"); loadDashboardData(); }, 600);
    }


    const erpUser = JSON.parse(localStorage.getItem("erp_user"));
    if (erpUser) {
        const upName = document.getElementById("user-profile-name");
        const upRole = document.getElementById("user-profile-role");
        const upAvatar = document.getElementById("user-profile-avatar");

        const dpAvatar = document.getElementById("dropdown-profile-avatar");
        const dpName = document.getElementById("dropdown-profile-name");
        const dpEmail = document.getElementById("dropdown-profile-email");

        if (upName) upName.textContent = erpUser.name;
        if (upRole) upRole.textContent = erpUser.role;
        if (upAvatar) upAvatar.textContent = erpUser.avatar || erpUser.name.split(' ').map(n => n[0]).join('').toUpperCase();

        if (dpAvatar) dpAvatar.textContent = erpUser.avatar || erpUser.name.split(' ').map(n => n[0]).join('').toUpperCase();
        if (dpName) dpName.textContent = erpUser.name;
        if (dpEmail) dpEmail.textContent = erpUser.email;

        const welcomeMessage = document.getElementById("welcome-message");
        if (welcomeMessage) {
            const firstName = erpUser.name ? erpUser.name.split(' ')[0] : 'Kullanıcı';
            welcomeMessage.innerHTML = `Hoş geldin, ${firstName}! 👋`;
        }


        if (erpUser.id !== undefined) {
            applyRolePermissions(erpUser.id);
        }
    }


    function saveTableData(key, tbodySelector) {
        const tbody = document.querySelector(tbodySelector);
        if (tbody) {
            localStorage.setItem(`erp-table-${key}`, tbody.innerHTML);
        }
    }

    function applyRolePermissions(userId) {
        const code = parseInt(userId, 10) || 999;


        let allowedSections = [];
        const isMaintenance = (code >= 70 && code <= 79);
        const isAdmin = (code >= 1 && code <= 19);

        if (isAdmin) {
            allowedSections = ["dashboard", "sales", "purchasing", "warehouse", "production", "finance", "hr", "quality", "reports", "projects", "maintenance-logs", "maintenance-machines", "maintenance-spare-parts"];
        } else if (code >= 20 && code <= 29) {
            allowedSections = ["dashboard", "quality"];
        } else if (code >= 30 && code <= 39) {
            allowedSections = ["dashboard", "purchasing"];
        } else if (code >= 40 && code <= 49) {
            allowedSections = ["dashboard", "projects"];
        } else if (code >= 50 && code <= 59) {
            allowedSections = ["dashboard", "sales", "production"];
        } else if (code >= 60 && code <= 69) {
            allowedSections = ["dashboard", "warehouse"];
        } else if (isMaintenance) {
            allowedSections = ["dashboard", "maintenance-logs", "maintenance-machines", "maintenance-spare-parts"];
        } else if (code >= 80 && code <= 89) {
            allowedSections = ["dashboard", "hr"];
        } else if (code >= 90 && code <= 99) {
            allowedSections = ["dashboard", "production"];
        } else if (code >= 100 && code <= 109) {
            allowedSections = ["dashboard", "finance", "reports"];
        } else {
            allowedSections = ["dashboard"];
        }

        // Topbar Bakım dropdown'unu sadece bakım sorumlusu ve yöneticiler görsün
        const maintDropdownContainer = document.querySelector(".maintenance-dropdown-container");
        if (maintDropdownContainer) {
            maintDropdownContainer.style.display = (isAdmin || isMaintenance) ? "inline-block" : "none";
        }
        // Sidebar Bakım menüsünü sadece bakım sorumlusu ve yöneticiler görsün
        const maintMenuItem = document.getElementById("menu-item-maintenance");
        if (maintMenuItem) {
            maintMenuItem.style.display = (isAdmin || isMaintenance) ? "" : "none";
        }


        const menuItems = document.querySelectorAll(".sidebar-menu .menu-item");
        menuItems.forEach(item => {
            const section = item.getAttribute("data-section");
            if (section) {
                if (allowedSections.includes(section)) {
                    item.style.display = "";
                } else {
                    item.style.display = "none";
                }
            }
        });


        const activeItem = document.querySelector(".sidebar-menu .menu-item.active");
        if (activeItem) {
            const activeSection = activeItem.getAttribute("data-section");
            if (activeSection && !allowedSections.includes(activeSection)) {
                const dashboardItem = Array.from(menuItems).find(i => i.getAttribute("data-section") === "dashboard");
                if (dashboardItem) {
                    dashboardItem.click();
                }
            }
        }
    }

    function loadAllTables() {
        const TABLE_SECTORS = {
            "dashboard-orders": "#section-dashboard .custom-table tbody",
            "warehouse-inventory": "#section-warehouse .custom-table tbody",
            "reports-list": "#section-reports .custom-table tbody"
        };

        const initialized = localStorage.getItem("erp-tables-initialized");

        if (!initialized) {

            for (const [key, selector] of Object.entries(TABLE_SECTORS)) {
                saveTableData(key, selector);
            }
            localStorage.setItem("erp-tables-initialized", "true");
        } else {

            for (const [key, selector] of Object.entries(TABLE_SECTORS)) {
                const tbody = document.querySelector(selector);
                const savedHtml = localStorage.getItem(`erp-table-${key}`);
                if (tbody && savedHtml !== null) {
                    tbody.innerHTML = savedHtml;
                }
            }
        }
    }


    loadAllTables();

    const dateEl = document.getElementById("current-date");
    if (dateEl) {
        dateEl.textContent = new Date().toLocaleDateString('tr-TR', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
    }


    const menuItems = document.querySelectorAll(".sidebar-menu .menu-item");
    const sections = document.querySelectorAll(".erp-section");
    const pageTitle = document.getElementById("page-title");
    const breadcrumbCurrent = document.getElementById("breadcrumb-current");

    menuItems.forEach(item => {
        item.addEventListener("click", () => {
            const target = item.getAttribute("data-section");
            if (!target) return;
            menuItems.forEach(i => i.classList.remove("active"));
            item.classList.add("active");
            sections.forEach(sec => {
                sec.classList.remove("active");
                sec.style.display = "";
                if (sec.id === `section-${target}`) sec.classList.add("active");
            });

            if (target === "warehouse") {
                const iframe = document.getElementById("depo-iframe");
                if (iframe) {
                    iframe.src = "/otomasyon";
                }
            } else if (target === "hr") {
                loadHREmployees();
            } else if (target === "purchasing") {
                loadPurchasingRequests();
            } else if (target === "production") {
                loadProductionOrders();
            } else if (target === "finance") {
                loadFinanceInvoices();
            } else if (target === "quality") {
                loadQualityNcrs();
            } else if (target === "projects") {
                loadProjects();
            } else if (target === "sales") {
                loadSalesOrders();
            } else if (target === "maintenance-logs") {
                loadMaintenanceLogs();
            } else if (target === "maintenance-machines") {
                loadMaintenanceMachines();
            } else if (target === "maintenance-spare-parts") {
                loadMaintenanceSpareParts();
            }

            const label = item.querySelector("span").textContent;
            if (pageTitle) pageTitle.textContent = label;
            if (breadcrumbCurrent) breadcrumbCurrent.textContent = label;
            setTimeout(() => initCharts(), 50);
            closeMobileSidebar();
            closeAllDropdowns();
        });
    });


    const mobileToggle = document.getElementById("mobile-toggle");
    const sidebar = document.getElementById("sidebar");
    const sidebarOverlay = document.getElementById("sidebar-overlay");

    if (mobileToggle) mobileToggle.addEventListener("click", () => { sidebar.classList.toggle("open"); sidebarOverlay.classList.toggle("open"); });
    if (sidebarOverlay) sidebarOverlay.addEventListener("click", closeMobileSidebar);
    function closeMobileSidebar() { if (sidebar) sidebar.classList.remove("open"); if (sidebarOverlay) sidebarOverlay.classList.remove("open"); }





    const fullscreenBtn = document.getElementById("fullscreen-btn");
    if (fullscreenBtn) {
        fullscreenBtn.addEventListener("click", () => {
            if (!document.fullscreenElement) {
                document.documentElement.requestFullscreen();
                fullscreenBtn.innerHTML = '<i class="fas fa-compress"></i>';
                showToast("info", "Tam Ekran", "Tam ekran moduna geçildi. ESC ile çıkabilirsiniz.");
            } else {
                document.exitFullscreen();
                fullscreenBtn.innerHTML = '<i class="fas fa-expand"></i>';
            }
        });
    }


    const notifBtn = document.getElementById("notification-btn");
    const notifPanel = document.getElementById("notification-panel");
    const notifBadge = notifBtn?.querySelector(".notification-badge");

    async function loadNotifications(showToastIfNew = false) {
        try {
            const res = await fetch("/api/notifications");
            const data = await res.json();
            if (data && !data.error) {
                const notifList = document.getElementById("notif-list");
                if (!notifList) return;

                const prevUnreadIds = new Set(
                    Array.from(document.querySelectorAll(".notif-item.unread")).map(el => el.getAttribute("data-id"))
                );

                let html = "";
                data.forEach(item => {
                    const unreadClass = item.is_read ? "" : "unread";
                    const colorClass = item.type === "danger" ? "bg-bordo" : 
                                       item.type === "success" ? "bg-green" : 
                                       item.type === "warning" ? "bg-amber" : "bg-blue";
                    
                    html += `
                        <div class="notif-item ${unreadClass}" data-id="${item.id}">
                            <div class="notif-icon ${colorClass}"><i class="${item.icon}"></i></div>
                            <div class="notif-content">
                                <p><strong>${item.title}:</strong> ${item.message}</p>
                                <span class="notif-time">${item.time_str}</span>
                            </div>
                            <button class="notif-dismiss" title="Kaldır">×</button>
                        </div>
                    `;

                    if (showToastIfNew && !item.is_read && !prevUnreadIds.has(String(item.id))) {
                        showToast(item.type, item.title, item.message);
                    }
                });

                notifList.innerHTML = html;
                updateNotifBadge();
            }
        } catch (err) {
            console.error("Bildirimler yüklenirken hata:", err);
        }
    }

    function updateNotifBadge() {
        const unread = document.querySelectorAll(".notif-item.unread").length;
        if (notifBadge) {
            notifBadge.textContent = unread;
            notifBadge.style.display = unread > 0 ? "flex" : "none";
        }
    }

    if (notifBtn) {
        notifBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            closeAllDropdowns();
            notifPanel.classList.toggle("open");
            if (notifPanel.classList.contains("open")) {
                loadNotifications();
            }
        });
    }

    const notifClearBtn = document.getElementById("notif-clear-btn");
    if (notifClearBtn) {
        notifClearBtn.addEventListener("click", () => {
            fetch("/api/notifications/read-all", { method: "POST" })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    document.querySelectorAll(".notif-item.unread").forEach(item => item.classList.remove("unread"));
                    updateNotifBadge();
                    showToast("success", "Bildirimler", "Tüm bildirimler okundu olarak işaretlendi.");
                    loadNotifications();
                }
            });
        });
    }

    const notifList = document.getElementById("notif-list");
    if (notifList) {
        notifList.addEventListener("click", (e) => {
            const dismissBtn = e.target.closest(".notif-dismiss");
            const item = e.target.closest(".notif-item");
            if (!item) return;

            const notifId = item.getAttribute("data-id");

            if (dismissBtn) {
                e.stopPropagation();
                fetch(`/api/notifications/${notifId}`, { method: "DELETE" })
                .then(res => res.json())
                .then(data => {
                    if (data.success) {
                        item.style.transition = "all 0.3s ease";
                        item.style.opacity = "0";
                        item.style.maxHeight = "0";
                        item.style.padding = "0 18px";
                        item.style.overflow = "hidden";
                        setTimeout(() => { item.remove(); updateNotifBadge(); }, 300);
                    }
                });
            } else {
                if (item.classList.contains("unread")) {
                    fetch(`/api/notifications/${notifId}/read`, { method: "POST" })
                    .then(res => res.json())
                    .then(data => {
                        if (data.success) {
                            item.classList.remove("unread");
                            updateNotifBadge();
                        }
                    });
                }
            }
        });
    }

    document.getElementById("notif-view-all")?.addEventListener("click", () => {
        notifPanel.classList.remove("open");
        modalTitle.textContent = "Tüm Bildirimler";

        if (notifList && notifList.children.length > 0) {
            let listHTML = "";
            Array.from(notifList.children).forEach(item => {
                const icon = item.querySelector(".notif-icon")?.outerHTML || "";
                const content = item.querySelector(".notif-content")?.outerHTML || "";
                const isUnread = item.classList.contains("unread") ? "unread" : "";
                const notifId = item.getAttribute("data-id");

                listHTML += `
                    <div class="modal-notif-item ${isUnread}" data-id="${notifId}" style="display: flex; align-items: flex-start; gap: 16px; padding: 16px; border-bottom: 1px solid var(--cream-200); position: relative; cursor: pointer;">
                        ${icon}
                        <div style="flex: 1;">
                            ${content}
                        </div>
                    </div>
                `;
            });
            modalBody.innerHTML = `
                <div class="modal-notif-list" style="max-height: 400px; overflow-y: auto;">
                    ${listHTML}
                </div>
            `;

            setTimeout(() => {
                const modalList = document.querySelector(".modal-notif-list");
                modalList?.addEventListener("click", (e) => {
                    const modalItem = e.target.closest(".modal-notif-item");
                    if (!modalItem) return;
                    
                    const notifId = modalItem.getAttribute("data-id");
                    if (modalItem.classList.contains("unread")) {
                        fetch(`/api/notifications/${notifId}/read`, { method: "POST" })
                        .then(res => res.json())
                        .then(data => {
                            if (data.success) {
                                modalItem.classList.remove("unread");
                                loadNotifications();
                            }
                        });
                    }
                });
            }, 50);
        } else {
            modalBody.innerHTML = "<p style='text-align: center; padding: 20px; color: var(--text-muted);'>Yeni bildirim bulunmuyor.</p>";
        }

        const modalFooter = document.querySelector(".modal-footer");
        if (modalFooter) {
            modalFooter.style.display = "none";
        }
        modalOverlay.classList.add("open");
    });

    // Load initially and set 10s poll
    loadNotifications(false);
    setInterval(() => {
        loadNotifications(true);
    }, 10000);


    const profileToggle = document.getElementById("profile-dropdown-toggle");
    const profileDropdown = document.getElementById("profile-dropdown");

    if (profileToggle) {
        profileToggle.addEventListener("click", (e) => {
            e.stopPropagation();
            closeAllDropdowns();
            profileDropdown.classList.toggle("open");
        });
    }

    document.getElementById("pd-profile")?.addEventListener("click", () => { closeAllDropdowns(); showToast("info", "Profil", "Profil sayfası açılıyor..."); });
    document.getElementById("pd-settings")?.addEventListener("click", () => { closeAllDropdowns(); showToast("info", "Ayarlar", "Sistem ayarları paneli açılıyor..."); });
    document.getElementById("pd-activity")?.addEventListener("click", () => { closeAllDropdowns(); showToast("info", "Aktivite", "Son 30 günlük aktivite geçmişi yükleniyor..."); });
    document.getElementById("pd-logout")?.addEventListener("click", () => {
        closeAllDropdowns();
        showToast("warning", "Çıkış", "Oturumunuz sonlandırılıyor...");
        fetch("/api/logout", { method: "POST" })
        .finally(() => {
            localStorage.removeItem("erp_user");
            window.location.href = "/erp/login.html";
        });
    });


    function closeAllDropdowns() {
        notifPanel?.classList.remove("open");
        profileDropdown?.classList.remove("open");
    }
    document.addEventListener("click", (e) => {
        if (!e.target.closest("#notification-panel") && !e.target.closest("#notification-btn")) notifPanel?.classList.remove("open");
        if (!e.target.closest("#profile-dropdown") && !e.target.closest("#profile-dropdown-toggle")) profileDropdown?.classList.remove("open");
    });


    const modalOverlay = document.getElementById("modal-overlay");
    const modalTitle = document.getElementById("modal-title");
    const modalBody = document.getElementById("modal-body");
    const modalClose = document.getElementById("modal-close");
    const modalCancel = document.getElementById("modal-cancel");
    const modalSubmit = document.getElementById("modal-submit");


    const FORMS = {
        sales: {
            title: "Yeni Sipariş Oluştur",
            fields: `
                <div class="form-row">
                    <div class="form-group"><label class="form-label">İş Emri No</label><input type="text" class="form-input" id="sales-is-emri-no" placeholder="Örn: 88094"></div>
                    <div class="form-group"><label class="form-label">Firma Sipariş No</label><input type="text" class="form-input" id="sales-firma-sip-no" placeholder="Örn: PO-992"></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Müşteri Kodu</label><input type="text" class="form-input" id="sales-musteri-kodu" placeholder="Örn: BRM 12059"></div>
                    <div class="form-group"><label class="form-label">Firma (Müşteri)</label><input type="text" class="form-input" id="sales-firma" placeholder="Örn: Ford Otosan" required></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Ürün Adı</label><input type="text" class="form-input" id="sales-urun" placeholder="Örn: CONTA MEMBRAN BANT" required></div>
                    <div class="form-group"><label class="form-label">Miktar</label><input type="number" class="form-input" id="sales-quantity" value="1" min="1" required></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Sipariş Tarihi</label><input type="date" class="form-input" id="sales-siparis-tarihi" value="2026-07-14" required></div>
                    <div class="form-group"><label class="form-label">Termin Tarihi</label><input type="date" class="form-input" id="sales-termin-tarihi" value="2026-07-21" required></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Koli Ölçüsü</label><input type="text" class="form-input" id="sales-koli-olcusu" placeholder="Örn: KL-20"></div>
                    <div class="form-group"><label class="form-label">Koli Adeti</label><input type="number" class="form-input" id="sales-koli-adeti" min="0" placeholder="Örn: 50"></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Lot</label><input type="text" class="form-input" id="sales-lot" placeholder="Örn: B1318"></div>
                    <div class="form-group"><label class="form-label">Sevk Şekli</label><input type="text" class="form-input" id="sales-sevk-sekli" placeholder="Örn: Bur-Bant"></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Açıklama</label><input type="text" class="form-input" id="sales-aciklama" placeholder="Sipariş notları..."></div>
                    <div class="form-group"><label class="form-label">Durum</label>
                        <select class="form-select" id="sales-status">
                            <option value="Üretime Başlanmamış">Üretime Başlanmamış</option>
                            <option value="Üretime Başlamış">Üretime Başlamış</option>
                            <option value="Üretimi Tamamlanmış">Üretimi Tamamlanmış</option>
                        </select>
                    </div>
                </div>`,
            toast: "Sipariş başarıyla oluşturuldu."
        },
        purchasing: {
            title: "Yeni Satın Alma Talebi",
            fields: `
                <div class="form-row"><div class="form-group"><label class="form-label">Tedarikçi</label><select class="form-select" id="purchasing-supplier"><option>3M Türkiye</option><option>BASF Kimya</option><option>Kordsa Global</option><option>Dow Chemical</option><option>Nuh Çimento</option></select></div><div class="form-group"><label class="form-label">Aciliyet</label><select class="form-select" id="purchasing-urgency"><option>Normal</option><option>Yüksek</option><option>Acil</option></select></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Malzeme</label><input type="text" class="form-input" id="purchasing-material" placeholder="Malzeme adı"></div><div class="form-group"><label class="form-label">Miktar</label><input type="text" class="form-input" id="purchasing-qty" placeholder="Örn: 5,000 m²"></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Tahmini Tutar (₺)</label><input type="number" class="form-input" id="purchasing-amount" placeholder="Örn: 45000"></div><div class="form-group"><label class="form-label">İstenen Tarih</label><input type="date" class="form-input" id="purchasing-date"></div></div>
                <div class="form-group"><label class="form-label">Açıklama</label><textarea class="form-textarea" id="purchasing-desc" placeholder="Talep detayları..."></textarea></div>`,
            toast: "Satın alma talebi #SAT-0092 oluşturuldu ve onaya gönderildi."
        },
        warehouse: {
            title: "Stok Giriş Kaydı",
            fields: `
                <div class="form-row"><div class="form-group"><label class="form-label">Stok Kodu</label><input type="text" class="form-input" id="warehouse-code" placeholder="Örn: HM-002"></div><div class="form-group"><label class="form-label">Malzeme Adı</label><input type="text" class="form-input" id="warehouse-material" placeholder="Malzeme adı"></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Miktar</label><input type="number" class="form-input" id="warehouse-qty" placeholder="Giriş miktarı"></div><div class="form-group"><label class="form-label">Birim</label><select class="form-select" id="warehouse-unit"><option>m²</option><option>kg</option><option>adet</option><option>rulo</option><option>lt</option></select></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Depo</label><select class="form-select" id="warehouse-depo"><option>A-1 Ana Depo</option><option>B-2 Hammadde</option><option>C-1 Yardımcı</option><option>D-1 Mamul</option></select></div><div class="form-group"><label class="form-label">İrsaliye No</label><input type="text" class="form-input" id="warehouse-invoice" placeholder="İrsaliye numarası"></div></div>`,
            toast: "Stok giriş kaydı başarıyla tamamlandı."
        },
        production: {
            title: "Yeni İş Emri",
            fields: `
                <div class="form-row"><div class="form-group"><label class="form-label">Ürün</label><select class="form-select" id="production-product"><option>Thinsulate TC2303</option><option>SilverTape 1200</option><option>PE Köpük Bant</option><option>Akustik Keçe</option></select></div><div class="form-group"><label class="form-label">Üretim Hattı</label><select class="form-select" id="production-line"><option>Hat-1 (Thinsulate)</option><option>Hat-2 (Bant/Tape)</option><option>Hat-3 (Köpük)</option></select></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Hedef Miktar (m²)</label><input type="number" class="form-input" id="production-qty" placeholder="Örn: 1200"></div><div class="form-group"><label class="form-label">Başlangıç Tarihi</label><input type="date" class="form-input" id="production-start" value="2026-07-10"></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Bitiş Tarihi</label><input type="date" class="form-input" id="production-end"></div><div class="form-group"><label class="form-label">Öncelik</label><select class="form-select" id="production-priority"><option>Normal</option><option>Yüksek</option><option>Acil</option></select></div></div>`,
            toast: "İş emri #IE-0313 oluşturuldu ve üretime planlandı."
        },
        finance: {
            title: "Yeni Fatura Kaydı",
            fields: `
                <div class="form-row"><div class="form-group"><label class="form-label">Fatura Türü</label><select class="form-select" id="finance-type"><option>Satış Faturası</option><option>Alış Faturası</option><option>İade Faturası</option></select></div><div class="form-group"><label class="form-label">Cari Hesap</label><select class="form-select" id="finance-account"><option>Ford Otosan A.Ş.</option><option>3M Türkiye</option><option>TOGG</option><option>BASF Kimya</option></select></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Fatura Tarihi</label><input type="date" class="form-input" id="finance-date" value="2026-07-10"></div><div class="form-group"><label class="form-label">Vade Tarihi</label><input type="date" class="form-input" id="finance-due"></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Tutar (₺)</label><input type="number" class="form-input" id="finance-amount" placeholder="Fatura tutarı"></div><div class="form-group"><label class="form-label">KDV (%)</label><select class="form-select" id="finance-tax"><option>%20</option><option>%10</option><option>%1</option><option>%0</option></select></div></div>`,
            toast: "Fatura kaydı başarıyla oluşturuldu."
        },
        hr: {
            title: "Yeni Personel Kaydı",
            fields: `
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Ad</label><input type="text" class="form-input" id="hr-firstname" placeholder="Ad"></div>
                    <div class="form-group"><label class="form-label">Soyad</label><input type="text" class="form-input" id="hr-lastname" placeholder="Soyad"></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">TC Kimlik No</label><input type="text" class="form-input" id="hr-tc" placeholder="11 haneli TC no" maxlength="11"></div>
                    <div class="form-group"><label class="form-label">Telefon</label><input type="tel" class="form-input" id="hr-phone" placeholder="+90 5XX XXX XXXX"></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">E-posta</label><input type="email" class="form-input" id="hr-email" placeholder="isim@burbant.com"></div>
                    <div class="form-group"><label class="form-label">Departman</label><select class="form-select" id="hr-dept"><option>Üretim</option><option>Kalite</option><option>Satın Alma</option><option>Proje Yönetimi</option><option>Planlama</option><option>Depo & Stok</option><option>Bakım & Onarım</option><option>İnsan Kaynakları</option><option>Finans & Muhasebe</option><option>Yönetim</option><option>Ar-Ge</option><option>İdari İşler</option></select></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Pozisyon</label><input type="text" class="form-input" id="hr-role" placeholder="Pozisyon adı"></div>
                    <div class="form-group"><label class="form-label">Giriş Tarihi</label><input type="date" class="form-input" id="hr-date" value="2026-07-10"></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label class="form-label">Maaş (₺)</label><input type="number" class="form-input" id="hr-salary" placeholder="Brüt maaş"></div>
                    <div class="form-group"><label class="form-label">Adres</label><input type="text" class="form-input" id="hr-address" placeholder="Ev Adresi"></div>
                </div>`,
            toast: "Personel kaydı başarıyla oluşturuldu."
        },
        quality: {
            title: "Yeni Kalite Denetim Kaydı",
            fields: `
                <div class="form-row"><div class="form-group"><label class="form-label">Ürün / Hat</label><select class="form-select" id="quality-target"><option>TC2303 / Hat-1</option><option>SilverTape / Hat-2</option><option>PE Köpük / Hat-3</option><option>Keçe Yalıtım</option></select></div><div class="form-group"><label class="form-label">Denetim Türü</label><select class="form-select" id="quality-type"><option>Proses Denetimi</option><option>Giriş Kalite</option><option>Final Kontrol</option><option>Müşteri Şikayeti</option></select></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Uygunsuzluk Seviyesi</label><select class="form-select" id="quality-level"><option>Minör</option><option>Majör</option><option>Kritik</option></select></div><div class="form-group"><label class="form-label">Sorumlu</label><select class="form-select" id="quality-owner"><option>Ayla Mammedova</option><option>Elif Kaya</option><option>Parviz Aslanov</option></select></div></div>
                <div class="form-group"><label class="form-label">Uygunsuzluk Tanımı</label><textarea class="form-textarea" id="quality-desc" placeholder="Detaylı açıklama..."></textarea></div>`,
            toast: "NCR kaydı #NCR-048 oluşturuldu ve sorumluya atandı."
        },
        reports: {
            title: "Rapor Oluştur",
            fields: `
                <div class="form-group"><label class="form-label">Rapor Türü</label><select class="form-select" id="reports-type"><option>Üretim Özet Raporu</option><option>Finansal Bilanço</option><option>Satış Performansı</option><option>Kalite Denetim Raporu</option><option>İK Performans Değerlendirme</option><option>Stok Durum Raporu</option></select></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Başlangıç Tarihi</label><input type="date" class="form-input" id="reports-start" value="2026-01-01"></div><div class="form-group"><label class="form-label">Bitiş Tarihi</label><input type="date" class="form-input" id="reports-end" value="2026-07-10"></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Format</label><select class="form-select" id="reports-format"><option>PDF</option><option>Excel (XLSX)</option><option>CSV</option></select></div><div class="form-group"><label class="form-label">Departman</label><select class="form-select" id="reports-dept"><option>Tümü</option><option>Üretim</option><option>Satış</option><option>Finans</option><option>İK</option></select></div></div>`,
            toast: "Rapor oluşturuluyor... Hazır olduğunda bildirim alacaksınız."
        },
        projects: {
            title: "Yeni Proje",
            fields: `
                <div class="form-group"><label class="form-label">Proje Adı</label><input type="text" class="form-input" id="project-name" placeholder="Proje adı"></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Öncelik</label><select class="form-select" id="project-priority"><option>Yüksek</option><option>Orta</option><option>Düşük</option></select></div><div class="form-group"><label class="form-label">Atanan Kişi</label><select class="form-select" id="project-assignee"><option>Parviz Aslanov</option><option>Sevinç Aslanova</option><option>Ceyhun Aslanov</option><option>Elif Kaya</option></select></div></div>
                <div class="form-row"><div class="form-group"><label class="form-label">Başlangıç</label><input type="date" class="form-input" id="project-start" value="2026-07-10"></div><div class="form-group"><label class="form-label">Son Tarih</label><input type="date" class="form-input" id="project-end"></div></div>
                <div class="form-group"><label class="form-label">Açıklama</label><textarea class="form-textarea" id="project-desc" placeholder="Proje detayları..."></textarea></div>`,
            toast: "Proje başarıyla oluşturuldu ve Kanban panosuna eklendi."
        }
    };


    let currentFormType = null;

    function openModal(formType) {
        const form = FORMS[formType];
        if (!form) return;
        currentFormType = formType;
        modalTitle.textContent = form.title;
        modalBody.innerHTML = form.fields;
        modalOverlay.classList.add("open");
    }

    window.openModal = openModal;
    window.openERPModal = openModal;

    function closeModal() {
        modalOverlay.classList.remove("open");
        currentFormType = null;
        const modalFooter = document.querySelector(".modal-footer");
        if (modalFooter) {
            modalFooter.style.display = "flex";
        }
    }

    modalClose?.addEventListener("click", closeModal);
    modalCancel?.addEventListener("click", closeModal);
    modalOverlay?.addEventListener("click", (e) => { if (e.target === modalOverlay) closeModal(); });


    modalSubmit?.addEventListener("click", () => {
        const form = FORMS[currentFormType];
        if (!form) return;


        if (currentFormType === "sales") {
            const is_emri_no = document.getElementById("sales-is-emri-no")?.value || "";
            const firma_siparis_no = document.getElementById("sales-firma-sip-no")?.value || "";
            const musteri_kodu = document.getElementById("sales-musteri-kodu")?.value || "";
            const firma = document.getElementById("sales-firma")?.value || "";
            const urun = document.getElementById("sales-urun")?.value || "";
            const quantity = document.getElementById("sales-quantity")?.value || "1";
            const siparis_tarihi = document.getElementById("sales-siparis-tarihi")?.value || "";
            const termin_tarihi = document.getElementById("sales-termin-tarihi")?.value || "";
            const koli_olcusu = document.getElementById("sales-koli-olcusu")?.value || "";
            const koli_adeti = document.getElementById("sales-koli-adeti")?.value || "";
            const lot = document.getElementById("sales-lot")?.value || "";
            const sevk_sekli = document.getElementById("sales-sevk-sekli")?.value || "";
            const aciklama = document.getElementById("sales-aciklama")?.value || "";
            const status = document.getElementById("sales-status")?.value || "Üretime Başlanmamış";

            if (!firma || !urun || !quantity || !termin_tarihi) {
                alert("Lütfen Firma, Ürün, Miktar ve Termin alanlarını doldurun.");
                return;
            }

            modalSubmit.disabled = true;

            fetch("/api/sales-orders", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    is_emri_no: is_emri_no,
                    firma_siparis_no: firma_siparis_no,
                    musteri_kodu: musteri_kodu,
                    firma: firma,
                    urun: urun,
                    quantity: parseInt(quantity),
                    siparis_tarihi: siparis_tarihi,
                    termin_tarihi: termin_tarihi,
                    koli_olcusu: koli_olcusu,
                    koli_adeti: koli_adeti ? parseInt(koli_adeti) : null,
                    lot: lot,
                    sevk_sekli: sevk_sekli,
                    aciklama: aciklama,
                    status: status
                })
            })
            .then(res => res.json())
            .then(data => {
                modalSubmit.disabled = false;
                if (data.success) {
                    closeModal();
                    showToast("success", "Kayıt Başarılı", data.message || "Sipariş başarıyla oluşturuldu.");
                    loadSalesOrders();
                    loadDashboardData();
                    setTimeout(applyConditionalHighlighting, 100);
                } else {
                    alert("Hata: " + (data.message || "Sipariş oluşturulamadı."));
                }
            })
            .catch(err => {
                modalSubmit.disabled = false;
                console.error("Sipariş eklenirken hata:", err);
                alert("Sunucu bağlantı hatası.");
            });
            return;
        }
        else if (currentFormType === "warehouse") {
            const code = document.getElementById("warehouse-code")?.value || "HM-002";
            const material = document.getElementById("warehouse-material")?.value || "Malzeme";
            const qty = document.getElementById("warehouse-qty")?.value || "0";
            const unit = document.getElementById("warehouse-unit")?.value || "m²";
            const depo = document.getElementById("warehouse-depo")?.value || "A-1 Ana Depo";

            const whTableBody = document.querySelector("#section-warehouse .custom-table tbody");
            if (whTableBody) {
                let exists = false;
                whTableBody.querySelectorAll("tr").forEach(row => {
                    const cells = row.querySelectorAll("td");
                    if (cells.length > 1 && cells[0].textContent.trim() === code) {
                        const currentCell = cells[3];
                        const currentVal = parseQuantity(currentCell.textContent);
                        const newVal = currentVal + parseInt(qty);
                        currentCell.textContent = newVal.toLocaleString('tr-TR');
                        cells[6].innerHTML = `<span class="badge badge-success">Yeterli</span>`;
                        exists = true;
                    }
                });

                if (!exists) {
                    const newRow = document.createElement("tr");
                    newRow.innerHTML = `
                        <td><strong>${code}</strong></td>
                        <td>${material}</td>
                        <td>${unit}</td>
                        <td>${parseInt(qty).toLocaleString('tr-TR')}</td>
                        <td>${Math.round(parseInt(qty) * 0.2).toLocaleString('tr-TR')}</td>
                        <td>${depo}</td>
                        <td><span class="badge badge-success">Yeterli</span></td>
                    `;
                    whTableBody.insertBefore(newRow, whTableBody.firstChild);
                }
            }

            // Update stats cards in warehouse
            const whStats = document.querySelectorAll("#section-warehouse .stat-value");
            if (whStats.length > 2) {
                const currentIn = parseInt(whStats[2].textContent) || 0;
                whStats[2].textContent = currentIn + 1;
            }

            // Save table to LocalStorage
            saveTableData("warehouse-inventory", "#section-warehouse .custom-table tbody");
        }
        else if (currentFormType === "hr") {
            const fname = document.getElementById("hr-firstname")?.value || "";
            const lname = document.getElementById("hr-lastname")?.value || "";
            const dept = document.getElementById("hr-dept")?.value || "";
            const role = document.getElementById("hr-role")?.value || "";
            const date = document.getElementById("hr-date")?.value || "";
            const salary = document.getElementById("hr-salary")?.value || "0";
            const email = document.getElementById("hr-email")?.value || "";
            const tc = document.getElementById("hr-tc")?.value || "";
            const phone = document.getElementById("hr-phone")?.value || "";
            const address = document.getElementById("hr-address")?.value || "";

            if (!tc || !fname || !lname || !email || !date) {
                alert("Lütfen Kimlik No, Ad, Soyad, E-posta ve Giriş Tarihi alanlarını doldurun.");
                return;
            }

            modalSubmit.disabled = true;
            fetch("/api/hr", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    tc_no: tc,
                    first_name: fname,
                    last_name: lname,
                    email: email,
                    phone: phone,
                    department: dept,
                    position: role,
                    hire_date: date,
                    salary: parseFloat(salary),
                    status: "Aktif",
                    address: address
                })
            })
            .then(res => res.json())
            .then(data => {
                modalSubmit.disabled = false;
                if (data.success) {
                    closeModal();
                    showToast("success", "Kayıt Başarılı", data.message);
                    loadHREmployees();
                } else {
                    alert("Hata: " + (data.message || "Personel eklenemedi."));
                }
            })
            .catch(err => {
                modalSubmit.disabled = false;
                console.error("İK eklenirken hata:", err);
                alert("Sunucu bağlantı hatası.");
            });
            return;
        }
        else if (currentFormType === "purchasing") {
            const supplier = document.getElementById("purchasing-supplier")?.value || "";
            const urgency = document.getElementById("purchasing-urgency")?.value || "Normal";
            const material = document.getElementById("purchasing-material")?.value || "";
            const qty = document.getElementById("purchasing-qty")?.value || "";
            const amount = document.getElementById("purchasing-amount")?.value || "0";
            const date = document.getElementById("purchasing-date")?.value || "";
            const desc = document.getElementById("purchasing-desc")?.value || "";

            if (!supplier || !material || !qty || !date) {
                alert("Lütfen Tedarikçi, Malzeme, Miktar ve Tarih alanlarını doldurun.");
                return;
            }

            modalSubmit.disabled = true;
            fetch("/api/purchasing", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    supplier: supplier,
                    urgency: urgency,
                    material: material,
                    quantity: qty,
                    estimated_amount: parseFloat(amount),
                    required_date: date,
                    description: desc,
                    status: "Onay Bekliyor"
                })
            })
            .then(res => res.json())
            .then(data => {
                modalSubmit.disabled = false;
                if (data.success) {
                    closeModal();
                    showToast("success", "Kayıt Başarılı", data.message);
                    loadPurchasingRequests();
                } else {
                    alert("Hata: " + (data.message || "Talep oluşturulamadı."));
                }
            })
            .catch(err => {
                modalSubmit.disabled = false;
                console.error("Satın alma eklenirken hata:", err);
                alert("Sunucu bağlantı hatası.");
            });
            return;
        }
        else if (currentFormType === "production") {
            const product = document.getElementById("production-product")?.value || "";
            const line = document.getElementById("production-line")?.value || "";
            const qty = document.getElementById("production-qty")?.value || "0";
            const start = document.getElementById("production-start")?.value || "";
            const end = document.getElementById("production-end")?.value || "";
            const priority = document.getElementById("production-priority")?.value || "Normal";

            if (!product || !line || parseInt(qty) <= 0 || !start) {
                alert("Lütfen Ürün, Üretim Hattı, Hedef Miktar ve Başlangıç Tarihi alanlarını doldurun.");
                return;
            }

            modalSubmit.disabled = true;
            fetch("/api/production", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    product_name: product,
                    production_line: line,
                    target_quantity: parseInt(qty),
                    start_date: start,
                    end_date: end || null,
                    priority: priority,
                    progress: 0,
                    status: "Planlandı"
                })
            })
            .then(res => res.json())
            .then(data => {
                modalSubmit.disabled = false;
                if (data.success) {
                    closeModal();
                    showToast("success", "Kayıt Başarılı", data.message);
                    loadProductionOrders();
                } else {
                    alert("Hata: " + (data.message || "İş emri oluşturulamadı."));
                }
            })
            .catch(err => {
                modalSubmit.disabled = false;
                console.error("İş emri eklenirken hata:", err);
                alert("Sunucu bağlantı hatası.");
            });
            return;
        }
        else if (currentFormType === "finance") {
            const type = document.getElementById("finance-type")?.value || "";
            const account = document.getElementById("finance-account")?.value || "";
            const date = document.getElementById("finance-date")?.value || "";
            const due = document.getElementById("finance-due")?.value || "";
            const amount = document.getElementById("finance-amount")?.value || "0";
            const tax = document.getElementById("finance-tax")?.value || "%20";
            const tax_rate = parseInt(tax.replace("%", "")) || 20;

            if (!type || !account || !date || parseFloat(amount) <= 0) {
                alert("Lütfen Fatura Türü, Cari Hesap, Fatura Tarihi ve Tutar alanlarını doldurun.");
                return;
            }

            modalSubmit.disabled = true;
            fetch("/api/finance", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    invoice_type: type,
                    customer_name: account,
                    invoice_date: date,
                    due_date: due || null,
                    amount: parseFloat(amount),
                    tax_rate: tax_rate,
                    status: "Beklemede"
                })
            })
            .then(res => res.json())
            .then(data => {
                modalSubmit.disabled = false;
                if (data.success) {
                    closeModal();
                    showToast("success", "Kayıt Başarılı", data.message);
                    loadFinanceInvoices();
                } else {
                    alert("Hata: " + (data.message || "Fatura kaydedilemedi."));
                }
            })
            .catch(err => {
                modalSubmit.disabled = false;
                console.error("Fatura eklenirken hata:", err);
                alert("Sunucu bağlantı hatası.");
            });
            return;
        }
        else if (currentFormType === "quality") {
            const target = document.getElementById("quality-target")?.value || "";
            const type = document.getElementById("quality-type")?.value || "";
            const level = document.getElementById("quality-level")?.value || "Minör";
            const owner = document.getElementById("quality-owner")?.value || "";
            const desc = document.getElementById("quality-desc")?.value || "";

            if (!target || !type || !owner || !desc) {
                alert("Lütfen Ürün/Hat, Denetim Türü, Sorumlu ve Tanım alanlarını doldurun.");
                return;
            }

            modalSubmit.disabled = true;
            fetch("/api/quality", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    target_line: target,
                    audit_type: type,
                    nonconformity_level: level,
                    responsible_person: owner,
                    description: desc,
                    status: "Açık"
                })
            })
            .then(res => res.json())
            .then(data => {
                modalSubmit.disabled = false;
                if (data.success) {
                    closeModal();
                    showToast("success", "Kayıt Başarılı", data.message);
                    loadQualityNcrs();
                } else {
                    alert("Hata: " + (data.message || "NCR raporu oluşturulamadı."));
                }
            })
            .catch(err => {
                modalSubmit.disabled = false;
                console.error("NCR eklenirken hata:", err);
                alert("Sunucu bağlantı hatası.");
            });
            return;
        }
        else if (currentFormType === "projects") {
            const name = document.getElementById("project-name")?.value || "";
            const priority = document.getElementById("project-priority")?.value || "Orta";
            const assignee = document.getElementById("project-assignee")?.value || "";
            const start = document.getElementById("project-start")?.value || "";
            const end = document.getElementById("project-end")?.value || "";
            const desc = document.getElementById("project-desc")?.value || "";

            if (!name || !assignee || !start) {
                alert("Lütfen Proje Adı, Atanan Kişi ve Başlangıç Tarihi alanlarını doldurun.");
                return;
            }

            modalSubmit.disabled = true;
            fetch("/api/projects", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    project_name: name,
                    priority: priority,
                    assignee: assignee,
                    start_date: start,
                    end_date: end || null,
                    description: desc,
                    status: "Yapılacak"
                })
            })
            .then(res => res.json())
            .then(data => {
                modalSubmit.disabled = false;
                if (data.success) {
                    closeModal();
                    showToast("success", "Kayıt Başarılı", data.message);
                    loadProjects();
                } else {
                    alert("Hata: " + (data.message || "Proje oluşturulamadı."));
                }
            })
            .catch(err => {
                modalSubmit.disabled = false;
                console.error("Proje eklenirken hata:", err);
                alert("Sunucu bağlantı hatası.");
            });
            return;
        }

        closeModal();
        showToast("success", "Kayıt Başarılı", form.toast);
        setTimeout(applyConditionalHighlighting, 100);
    });

    // Bind all "Yeni X" buttons to their respective modals
    document.querySelectorAll(".btn-primary").forEach(btn => {
        const text = btn.textContent.trim().toLowerCase();
        const section = btn.closest(".erp-section");
        if (!section) return;
        const sectionId = section.id.replace("section-", "");

        btn.addEventListener("click", (e) => {
            e.preventDefault();
            if (FORMS[sectionId]) {
                openModal(sectionId);
            }
        });
    });

    // =========================================================================
    //  FILTER SELECTS (Table Filtering)
    // =========================================================================
    document.querySelectorAll(".filter-select").forEach(select => {
        select.addEventListener("change", () => {
            const filter = select.value.toLowerCase();
            const table = select.closest(".card")?.querySelector(".custom-table tbody");
            if (!table) return;

            table.querySelectorAll("tr").forEach(row => {
                if (filter === "tümü" || filter === "") {
                    row.style.display = "";
                    return;
                }
                const badges = row.querySelectorAll(".badge");
                let match = false;
                badges.forEach(badge => {
                    if (badge.textContent.toLowerCase().includes(filter)) match = true;
                });
                row.style.display = match ? "" : "none";
            });

            showToast("info", "Filtre Uygulandı", `Tablo "${select.value}" olarak filtrelendi.`);
        });
    });


    document.querySelectorAll(".btn-sm").forEach(btn => {
        if (btn.querySelector(".fa-download")) {
            btn.addEventListener("click", () => {
                const row = btn.closest("tr");
                const name = row?.querySelector("td strong")?.textContent || "Rapor";
                showToast("success", "İndirme Başladı", `"${name}" raporu indiriliyor...`);
            });
        }
    });


    document.querySelectorAll(".chip-btn").forEach(chip => {
        chip.addEventListener("click", () => {
            const group = chip.closest(".card-header-actions");
            group?.querySelectorAll(".chip-btn").forEach(c => c.classList.remove("active"));
            chip.classList.add("active");

            const range = chip.dataset.range;
            const rangeLabels = { "1W": "Son 1 Hafta", "1M": "Son 1 Ay", "3M": "Son 3 Ay", "1Y": "Son 1 Yıl" };


            if (charts["dashSalesTrendChart"]) {
                const chart = charts["dashSalesTrendChart"];
                const chartData = {
                    "1W": {
                        labels: ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"],
                        data: [12000, 15000, 18200, 14000, 22000, 8000, 5000]
                    },
                    "1M": {
                        labels: ["1. Hafta", "2. Hafta", "3. Hafta", "4. Hafta"],
                        data: [48000, 56000, 62000, 58000]
                    },
                    "3M": {
                        labels: ["Mayıs", "Haziran", "Temmuz"],
                        data: [210000, 228000, 248500]
                    },
                    "1Y": {
                        labels: ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz"],
                        data: [145000, 162000, 158000, 195000, 210000, 228000, 248500]
                    }
                };

                if (chartData[range]) {
                    chart.data.labels = chartData[range].labels;
                    chart.data.datasets[0].data = chartData[range].data;
                    chart.update();
                }
            }

            showToast("info", "Grafik Güncellendi", `Zaman aralığı "${rangeLabels[range] || range}" olarak değiştirildi.`);
        });
    });

    // =========================================================================
    //  TOAST NOTIFICATION SYSTEM
    // =========================================================================
    function showToast(type, title, message, duration = 4000) {
        const container = document.getElementById("toast-container");
        if (!container) return;

        const iconMap = { success: "fa-check-circle", error: "fa-times-circle", warning: "fa-exclamation-triangle", info: "fa-info-circle" };

        const toast = document.createElement("div");
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `
            <div class="toast-icon ti-${type}"><i class="fas ${iconMap[type] || 'fa-info-circle'}"></i></div>
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                <div class="toast-message">${message}</div>
            </div>
            <button class="toast-close">×</button>
            <div class="toast-progress"></div>
        `;

        container.appendChild(toast);

        // Close button
        toast.querySelector(".toast-close").addEventListener("click", () => removeToast(toast));

        // Auto remove
        setTimeout(() => removeToast(toast), duration);
    }

    function removeToast(toast) {
        if (toast.classList.contains("removing")) return;
        toast.classList.add("removing");
        setTimeout(() => toast.remove(), 300);
    }

    // Make showToast globally accessible
    window.showToast = showToast;

    // =========================================================================
    //  KEYBOARD SHORTCUTS
    // =========================================================================
    document.addEventListener("keydown", (e) => {
        // ESC closes modal/dropdowns
        if (e.key === "Escape") {
            closeModal();
            closeAllDropdowns();
        }
        // Ctrl+K focuses sidebar search
        if ((e.ctrlKey || e.metaKey) && e.key === "k") {
            e.preventDefault();
            sidebarSearch?.focus();
        }
    });

    // =========================================================================
    //  CHART RENDERING ENGINE
    // =========================================================================
    function initCharts() {
        if (typeof Chart === "undefined") return;

        function renderChart(id, config) {
            const canvas = document.getElementById(id);
            if (!canvas || canvas.offsetParent === null) return;
            if (charts[id]) charts[id].destroy();
            charts[id] = new Chart(canvas.getContext("2d"), config);
        }

        // Dashboard — Sales Trend
        (() => {
            const canvas = document.getElementById("dashSalesTrendChart");
            if (!canvas || canvas.offsetParent === null) return;
            const ctx = canvas.getContext("2d");
            const gradient = ctx.createLinearGradient(0, 0, 0, 220);
            gradient.addColorStop(0, "rgba(165, 28, 35, 0.18)");
            gradient.addColorStop(1, "rgba(165, 28, 35, 0.0)");

            let labels = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz"];
            let dataVal = [145000, 162000, 158000, 195000, 210000, 228000, 248500];

            if (window.dbChartsData && window.dbChartsData.dashSalesTrendChart) {
                const dbChart = window.dbChartsData.dashSalesTrendChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }

            renderChart("dashSalesTrendChart", {
                type: "line", data: {
                    labels: labels,
                    datasets: [{ label: "Satış (₺)", data: dataVal, borderColor: C.bordo, borderWidth: 3, fill: true, backgroundColor: gradient, tension: 0.4, pointRadius: 4, pointBackgroundColor: C.bordo, pointBorderColor: "#fff", pointBorderWidth: 2 }]
                },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { grid: { display: false }, ticks: { font: { size: 11, weight: 600 } } }, y: { grid: { color: "rgba(0,0,0,0.04)" }, beginAtZero: false, ticks: { font: { size: 11 }, callback: v => "₺" + (v / 1000) + "K" } } }, animation: { duration: 1500, easing: "easeOutQuart" } }
            });
        })();

        // Dashboard — HR Donut
        (() => {
            let labels = ["Üretim", "Mühendislik", "İdari"];
            let dataVal = [186, 75, 37];
            if (window.dbChartsData && window.dbChartsData.dashHrDonutChart) {
                const dbChart = window.dbChartsData.dashHrDonutChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("dashHrDonutChart", { type: "doughnut", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: [C.bordo, C.green, C.amber], borderWidth: 3, borderColor: "#fff" }] }, options: { responsive: true, maintainAspectRatio: false, cutout: "72%", plugins: { legend: { display: false }, tooltip: { callbacks: { label: ctx => ` ${ctx.label}: ${ctx.raw} kişi` } } }, animation: { animateRotate: true, duration: 1200 } } });
        })();

        // Sales — Bar
        (() => {
            let labels = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem"];
            let dataVal = [145, 162, 158, 195, 210, 228, 248];
            if (window.dbChartsData && window.dbChartsData.salesBarChart) {
                const dbChart = window.dbChartsData.salesBarChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("salesBarChart", { type: "bar", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: ["rgba(165,28,35,0.15)", "rgba(165,28,35,0.22)", "rgba(165,28,35,0.3)", "rgba(165,28,35,0.4)", "rgba(165,28,35,0.55)", "rgba(165,28,35,0.75)", C.bordo], borderRadius: 6, borderSkipped: false }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { grid: { display: false }, ticks: { font: { size: 10, weight: 600 } } }, y: { grid: { color: "rgba(0,0,0,0.04)" }, ticks: { font: { size: 10 }, callback: v => v + "K" } } } } });
        })();

        // Purchasing — Pie
        (() => {
            let labels = ["3M", "BASF", "Kordsa", "Dow", "Diğer"];
            let dataVal = [35, 20, 18, 12, 15];
            if (window.dbChartsData && window.dbChartsData.purchasingPieChart) {
                const dbChart = window.dbChartsData.purchasingPieChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("purchasingPieChart", { type: "doughnut", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: [C.bordo, C.green, C.plum, C.amber, C.muted], borderWidth: 2, borderColor: "#fff" }] }, options: { responsive: true, maintainAspectRatio: false, cutout: "65%", plugins: { legend: { position: "bottom", labels: { font: { size: 10, weight: 600 }, padding: 12, usePointStyle: true } } } } });
        })();

        // Warehouse — Horizontal Bar
        (() => {
            let labels = ["Hammadde", "Yardımcı", "Mamul", "Ambalaj"];
            let dataVal = [420, 280, 350, 197];
            if (window.dbChartsData && window.dbChartsData.warehouseBarChart) {
                const dbChart = window.dbChartsData.warehouseBarChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("warehouseBarChart", { type: "bar", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: [C.bordo, C.plum, C.green, C.amber], borderRadius: 6, borderSkipped: false }] }, options: { responsive: true, maintainAspectRatio: false, indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { grid: { color: "rgba(0,0,0,0.04)" } }, y: { grid: { display: false }, ticks: { font: { size: 11, weight: 600 } } } } } });
        })();

        // Production — Capacity Gauge
        (() => {
            let labels = ["Kullanılan", "Boşta"];
            let dataVal = [78, 22];
            if (window.dbChartsData && window.dbChartsData.productionCapacityChart) {
                const dbChart = window.dbChartsData.productionCapacityChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("productionCapacityChart", { type: "doughnut", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: [C.bordo, "rgba(165,28,35,0.08)"], borderWidth: 0 }] }, options: { responsive: true, maintainAspectRatio: false, cutout: "80%", rotation: -90, circumference: 180, plugins: { legend: { display: false }, tooltip: { enabled: false } } } });
        })();

        // Finance — Line
        (() => {
            const canvas = document.getElementById("financeLineChart");
            if (!canvas || canvas.offsetParent === null) return;
            const ctx = canvas.getContext("2d");
            const gG = ctx.createLinearGradient(0, 0, 0, 220); gG.addColorStop(0, "rgba(13,150,104,0.18)"); gG.addColorStop(1, "rgba(13,150,104,0)");
            const gR = ctx.createLinearGradient(0, 0, 0, 220); gR.addColorStop(0, "rgba(165,28,35,0.12)"); gR.addColorStop(1, "rgba(165,28,35,0)");

            let labels = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem"];
            let gelirData = [145, 162, 158, 195, 210, 228, 248];
            let giderData = [95, 105, 102, 118, 125, 140, 156];

            if (window.dbChartsData && window.dbChartsData.financeLineChart) {
                const dbChart = window.dbChartsData.financeLineChart;
                labels = dbChart.labels;
                gelirData = dbChart.datasets[0].data;
                giderData = dbChart.datasets[1].data;
            }
            renderChart("financeLineChart", { type: "line", data: { labels: labels, datasets: [{ label: "Gelir", data: gelirData, borderColor: C.green, borderWidth: 2.5, fill: true, backgroundColor: gG, tension: 0.4, pointRadius: 3 }, { label: "Gider", data: giderData, borderColor: C.bordo, borderWidth: 2.5, fill: true, backgroundColor: gR, tension: 0.4, pointRadius: 3 }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "top", labels: { font: { size: 11, weight: 600 }, usePointStyle: true, padding: 16 } } }, scales: { x: { grid: { display: false } }, y: { grid: { color: "rgba(0,0,0,0.04)" }, ticks: { callback: v => "₺" + v + "K" } } } } });
        })();

        // HR — Dept
        (() => {
            let labels = ["Üretim", "Ar-Ge", "Kalite", "Finans", "BT", "İdari"];
            let dataVal = [186, 42, 18, 12, 8, 32];
            if (window.dbChartsData && window.dbChartsData.hrDeptChart) {
                const dbChart = window.dbChartsData.hrDeptChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("hrDeptChart", { type: "doughnut", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: [C.bordo, C.green, C.amber, C.plum, C.teal, C.muted], borderWidth: 2, borderColor: "#fff" }] }, options: { responsive: true, maintainAspectRatio: false, cutout: "65%", plugins: { legend: { position: "bottom", labels: { font: { size: 10, weight: 600 }, padding: 10, usePointStyle: true } } } } });
        })();

        // Quality — Trend
        (() => {
            let labels = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem"];
            let dataVal = [96.2, 97.1, 96.8, 97.5, 97.9, 97.3, 97.8];
            if (window.dbChartsData && window.dbChartsData.qualityTrendChart) {
                const dbChart = window.dbChartsData.qualityTrendChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("qualityTrendChart", { type: "bar", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: "rgba(13,150,104,0.7)", borderRadius: 4, borderSkipped: false }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { grid: { display: false } }, y: { min: 95, max: 100, ticks: { callback: v => v + "%" } } } } });
        })();

        // R&D — Budget
        (() => {
            let labels = ["Akustik Membran", "PE Formülasyon", "EV Yalıtım", "AI Denetim", "Diğer"];
            let dataVal = [45, 30, 55, 25, 25];
            if (window.dbChartsData && window.dbChartsData.rndBudgetChart) {
                const dbChart = window.dbChartsData.rndBudgetChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("rndBudgetChart", { type: "doughnut", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: [C.bordo, C.green, C.plum, C.amber, C.muted], borderWidth: 2, borderColor: "#fff" }] }, options: { responsive: true, maintainAspectRatio: false, cutout: "60%", plugins: { legend: { position: "bottom", labels: { font: { size: 10, weight: 600 }, padding: 10, usePointStyle: true } }, tooltip: { callbacks: { label: ctx => ` ${ctx.label}: ₺${ctx.raw}K` } } } } });
        })();

        // CRM — Segment
        (() => {
            let labels = ["Otomotiv OEM", "Beyaz Eşya", "İnşaat", "Diğer"];
            let dataVal = [58, 18, 14, 10];
            if (window.dbChartsData && window.dbChartsData.crmSegmentChart) {
                const dbChart = window.dbChartsData.crmSegmentChart;
                labels = dbChart.labels;
                dataVal = dbChart.datasets[0].data;
            }
            renderChart("crmSegmentChart", { type: "doughnut", data: { labels: labels, datasets: [{ data: dataVal, backgroundColor: [C.bordo, C.green, C.amber, C.muted], borderWidth: 2, borderColor: "#fff" }] }, options: { responsive: true, maintainAspectRatio: false, cutout: "65%", plugins: { legend: { position: "bottom", labels: { font: { size: 10, weight: 600 }, padding: 10, usePointStyle: true } } } } });
        })();

        // Reports — Radar
        (() => {
            let labels = ["Üretim", "Satış", "Kalite", "İK", "Finans", "Lojistik"];
            let dataValThis = [85, 92, 97, 78, 88, 82];
            let dataValLast = [80, 85, 95, 75, 82, 78];
            if (window.dbChartsData && window.dbChartsData.reportsRadarChart) {
                const dbChart = window.dbChartsData.reportsRadarChart;
                labels = dbChart.labels;
                dataValThis = dbChart.datasets[0].data;
                dataValLast = dbChart.datasets[1].data;
            }
            renderChart("reportsRadarChart", { type: "radar", data: { labels: labels, datasets: [{ label: "Bu Ay", data: dataValThis, borderColor: C.bordo, backgroundColor: "rgba(165,28,35,0.1)", borderWidth: 2, pointRadius: 4, pointBackgroundColor: C.bordo }, { label: "Geçen Ay", data: dataValLast, borderColor: C.anthracite, backgroundColor: "rgba(33,34,36,0.06)", borderWidth: 2, pointRadius: 4, pointBackgroundColor: C.anthracite }] }, options: { responsive: true, maintainAspectRatio: false, scales: { r: { beginAtZero: true, max: 100, ticks: { font: { size: 9 }, stepSize: 20 }, pointLabels: { font: { size: 11, weight: 600 } }, grid: { color: "rgba(0,0,0,0.06)" } } }, plugins: { legend: { position: "top", labels: { font: { size: 11, weight: 600 }, usePointStyle: true, padding: 16 } } } } });
        })();

        // Reports — KPI
        (() => {
            let labels = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem"];
            let dataValProd = [28, 31, 29, 35, 38, 42, 45];
            let dataValSales = [145, 162, 158, 195, 210, 228, 248];
            if (window.dbChartsData && window.dbChartsData.reportsKpiChart) {
                const dbChart = window.dbChartsData.reportsKpiChart;
                labels = dbChart.labels;
                dataValProd = dbChart.datasets[0].data;
                dataValSales = dbChart.datasets[1].data;
            }
            renderChart("reportsKpiChart", { type: "bar", data: { labels: labels, datasets: [{ label: "Üretim (m²K)", data: dataValProd, backgroundColor: C.bordo, borderRadius: 4 }, { label: "Satış (₺K)", data: dataValSales, backgroundColor: C.anthracite, borderRadius: 4 }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "top", labels: { font: { size: 11, weight: 600 }, usePointStyle: true, padding: 16 } } }, scales: { x: { grid: { display: false } }, y: { grid: { color: "rgba(0,0,0,0.04)" } } } } });
        })();
    }

    // =========================================================================
    //  THEME & COLOR SYSTEM INITIALIZATION
    // =========================================================================
    const themeDrawer = document.getElementById("settings-drawer");
    const themeDrawerClose = document.getElementById("settings-drawer-close");
    const themeDrawerOverlay = document.getElementById("settings-drawer-overlay");
    const themeSettingsBtn = document.getElementById("theme-settings-btn");

    // Open/Close Drawer
    if (themeSettingsBtn) {
        themeSettingsBtn.addEventListener("click", () => {
            themeDrawer?.classList.add("open");
            themeDrawerOverlay?.classList.add("open");
        });
    }
    const closeDrawer = () => {
        themeDrawer?.classList.remove("open");
        themeDrawerOverlay?.classList.remove("open");
    };
    themeDrawerClose?.addEventListener("click", closeDrawer);
    themeDrawerOverlay?.addEventListener("click", closeDrawer);

    // Set Theme Mode (Dark/Light)
    function setThemeMode(mode) {
        const body = document.body;
        const btnLight = document.getElementById("theme-mode-light");
        const btnDark = document.getElementById("theme-mode-dark");

        if (mode === "dark") {
            body.classList.add("dark-mode");
            btnDark?.classList.add("active");
            btnLight?.classList.remove("active");
        } else {
            body.classList.remove("dark-mode");
            btnLight?.classList.add("active");
            btnDark?.classList.remove("active");
        }
        localStorage.setItem("erp-theme-mode", mode);
    }

    // Listen to theme mode button clicks
    document.querySelectorAll(".theme-mode-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            const mode = btn.getAttribute("data-mode");
            setThemeMode(mode);
        });
    });



    // =========================================================================
    //  CONDITIONAL HIGHLIGHTING ENGINE
    // =========================================================================
    const toggleHighValue = document.getElementById("toggle-high-value");
    const toggleLowStock = document.getElementById("toggle-low-stock");
    const toggleColoredBadges = document.getElementById("toggle-colored-badges");

    function parseAmount(text) {
        if (!text) return 0;
        const clean = text.replace('₺', '').replace(/,/g, '').replace(/\s/g, '');
        return parseFloat(clean) || 0;
    }

    function parseQuantity(text) {
        if (!text) return 0;
        const clean = text.replace(/m²/g, '').replace(/kg/g, '').replace(/rulo/g, '').replace(/,/g, '').replace(/\s/g, '');
        return parseFloat(clean) || 0;
    }

    function applyConditionalHighlighting() {
        // Rule 1: High Value Orders (> ₺1,000)
        const highlightHighValue = toggleHighValue ? toggleHighValue.checked : true;
        document.querySelectorAll(".custom-table tbody tr").forEach(row => {
            row.querySelectorAll("td").forEach(cell => {
                const text = cell.textContent.trim();
                if (text.includes("₺") && !cell.querySelector("button") && !cell.querySelector("a")) {
                    const value = parseAmount(text);
                    if (highlightHighValue && value > 1000) {
                        if (!cell.querySelector(".high-value-cell")) {
                            cell.innerHTML = `<span class="high-value-cell">${text}</span>`;
                        }
                    } else {
                        const badge = cell.querySelector(".high-value-cell");
                        if (badge) {
                            cell.textContent = badge.textContent;
                        }
                    }
                }
            });
        });

        // Rule 2: Low Stock Warning in Warehouse
        const highlightLowStock = toggleLowStock ? toggleLowStock.checked : true;
        const warehouseTableRows = document.querySelectorAll("#section-warehouse .custom-table tbody tr");
        warehouseTableRows.forEach(row => {
            const cells = row.querySelectorAll("td");
            if (cells.length >= 5) {
                const currentCell = cells[3];
                const minCell = cells[4];
                const currentText = currentCell.textContent.trim();

                const currentVal = parseQuantity(currentText);
                const minVal = parseQuantity(minCell.textContent);

                if (highlightLowStock && currentVal < minVal) {
                    const isCritical = currentVal <= (minVal * 0.5);
                    const cssClass = isCritical ? "critical-stock-highlight" : "low-stock-highlight";
                    const icon = isCritical ? '<i class="fas fa-triangle-exclamation" style="margin-right:4px;"></i>' : '<i class="fas fa-circle-exclamation" style="margin-right:4px;"></i>';

                    if (!currentCell.querySelector(".low-stock-highlight") && !currentCell.querySelector(".critical-stock-highlight")) {
                        currentCell.innerHTML = `<span class="${cssClass}">${icon}${currentText}</span>`;
                    }
                } else {
                    const span = currentCell.querySelector(".low-stock-highlight, .critical-stock-highlight");
                    if (span) {
                        currentCell.textContent = span.textContent.replace(/[^\d\.,]/g, '').trim(); // restore clean text
                    }
                }
            }
        });

        // Rule 3: Colored Badges
        const useColoredBadges = toggleColoredBadges ? toggleColoredBadges.checked : true;
        if (useColoredBadges) {
            document.body.classList.add("colored-badges");
        } else {
            document.body.classList.remove("colored-badges");
        }

        // Save states to localStorage
        localStorage.setItem("erp-toggle-high-value", highlightHighValue);
        localStorage.setItem("erp-toggle-low-stock", highlightLowStock);
        localStorage.setItem("erp-toggle-colored-badges", useColoredBadges);
    }
    window.applyConditionalHighlighting = applyConditionalHighlighting;

    // Connect checkboxes to logic
    [toggleHighValue, toggleLowStock, toggleColoredBadges].forEach(el => {
        el?.addEventListener("change", applyConditionalHighlighting);
    });

    // =========================================================================
    //  LOAD SAVED PREFERENCES
    // =========================================================================
    const savedMode = localStorage.getItem("erp-theme-mode") || "light";
    setThemeMode(savedMode);




    const savedHighValue = localStorage.getItem("erp-toggle-high-value");
    if (savedHighValue !== null && toggleHighValue) {
        toggleHighValue.checked = savedHighValue === "true";
    }

    const savedLowStock = localStorage.getItem("erp-toggle-low-stock");
    if (savedLowStock !== null && toggleLowStock) {
        toggleLowStock.checked = savedLowStock === "true";
    }

    const savedColoredBadges = localStorage.getItem("erp-toggle-colored-badges");
    if (savedColoredBadges !== null && toggleColoredBadges) {
        toggleColoredBadges.checked = savedColoredBadges === "true";
    }

    // Apply highlighting on load
    setTimeout(applyConditionalHighlighting, 100);

    // =========================================================================
    //  BAKIM YÖNETİMİ MODÜLÜ (BAKIMLAR, MAKİNELER, YEDEK PARÇALAR)
    // =========================================================================

    // Topbar Bakım Dropdown toggler
    const maintDropdownBtn = id("maintenance-dropdown-btn");
    const maintDropdownMenu = id("maintenance-dropdown-menu");
    if (maintDropdownBtn && maintDropdownMenu) {
        maintDropdownBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const isVisible = maintDropdownMenu.style.display === "block";
            maintDropdownMenu.style.display = isVisible ? "none" : "block";
        });
        document.addEventListener("click", () => {
            if (maintDropdownMenu) maintDropdownMenu.style.display = "none";
        });
    }

    // Sidebar Bakım Submenu toggler
    const maintSubmenuToggle = id("maintenance-submenu-toggle");
    const maintSidebarSubmenu = id("maintenance-sidebar-submenu");
    if (maintSubmenuToggle && maintSidebarSubmenu) {
        maintSubmenuToggle.addEventListener("click", (e) => {
            e.stopPropagation();
            const isHidden = maintSidebarSubmenu.style.display === "none";
            maintSidebarSubmenu.style.display = isHidden ? "block" : "none";
            const arrow = maintSubmenuToggle.querySelector(".submenu-arrow");
            if (arrow) {
                arrow.style.transform = isHidden ? "rotate(180deg)" : "rotate(0deg)";
            }
        });
    }

    // Generic function to navigate to target section
    function navigateToSection(sectionId, label) {
        if (!sectionId) return;
        const sections = document.querySelectorAll(".erp-section");
        const menuItems = document.querySelectorAll(".sidebar-menu .menu-item");
        
        menuItems.forEach(i => i.classList.remove("active"));
        sections.forEach(sec => {
            sec.classList.remove("active");
            sec.style.display = ""; // Remove any inline style override
            if (sec.id === `section-${sectionId}`) {
                sec.classList.add("active");
            }
        });

        // Set active menu item if matching
        const matchingMenuItem = Array.from(menuItems).find(i => i.getAttribute("data-section") === sectionId);
        if (matchingMenuItem) matchingMenuItem.classList.add("active");

        const pageTitle = id("page-title");
        const breadcrumbCurrent = id("breadcrumb-current");
        const labelsMap = {
            'dashboard': 'Dashboard',
            'maintenance-logs': 'Arıza & Bakım Yönetimi',
            'maintenance-machines': 'Makineler Envanteri',
            'maintenance-spare-parts': 'Yedek Parça Envanteri'
        };
        const titleText = label || labelsMap[sectionId] || "Bakım Yönetimi";
        if (pageTitle) pageTitle.textContent = titleText;
        if (breadcrumbCurrent) breadcrumbCurrent.textContent = titleText;

        if (sectionId === "maintenance-logs") loadMaintenanceLogs();
        else if (sectionId === "maintenance-machines") loadMaintenanceMachines();
        else if (sectionId === "maintenance-spare-parts") loadMaintenanceSpareParts();

        if (maintDropdownMenu) maintDropdownMenu.style.display = "none";
        closeMobileSidebar();
        
        const contentBody = document.querySelector(".content-body");
        if (contentBody) contentBody.scrollTop = 0;
    }
    window.navigateToSection = navigateToSection;

    // Connect all links with class .nav-target-link and data-section attributes
    document.querySelectorAll(".nav-target-link, .sidebar-submenu-list li, .maintenance-dropdown-menu a").forEach(link => {
        link.addEventListener("click", (e) => {
            const section = link.getAttribute("data-section") || link.closest("[data-section]")?.getAttribute("data-section");
            if (section) {
                e.preventDefault();
                e.stopPropagation();
                const label = link.textContent.trim();
                navigateToSection(section, label);
            }
        });
    });

    // Check URL Hash on load & on hash change
    function handleHashNavigation() {
        const hash = window.location.hash.replace("#", "").trim();
        if (hash) {
            if (hash === "maintenance-logs" || hash === "maintenance-machines" || hash === "maintenance-spare-parts") {
                navigateToSection(hash);
            }
        }
    }
    window.addEventListener("hashchange", handleHashNavigation);
    setTimeout(handleHashNavigation, 200);

    // Back button on Bakımlar page
    const btnBackFromLogs = id("btn-back-from-logs");
    if (btnBackFromLogs) {
        btnBackFromLogs.addEventListener("click", () => {
            navigateToSection("dashboard", "Dashboard");
        });
    }

    // Data stores for local filtering
    let maintenanceLogsData = [];
    let machinesData = [];
    let sparePartsData = [];

    // 1. LOAD BAKIMLAR (MAINTENANCE LOGS)
    async function loadMaintenanceLogs() {
        try {
            const res = await fetch("/api/maintenance/logs");
            if (!res.ok) return;
            maintenanceLogsData = await res.json();
            renderMaintenanceLogsTable(maintenanceLogsData);
        } catch (err) {
            console.error("loadMaintenanceLogs error:", err);
        }
    }

    function renderMaintenanceLogsTable(logs) {
        const tbody = id("maintenance-logs-tbody");
        if (!tbody) return;
        tbody.innerHTML = "";

        const badgeCount = id("maint-log-count-badge");
        if (badgeCount) badgeCount.textContent = `${logs.length} Bildirim Kaydı`;

        if (logs.length === 0) {
            tbody.innerHTML = `<tr><td colspan="10" class="text-center text-muted py-4">Kayıtlı bakım / arıza bulunamadı.</td></tr>`;
            return;
        }

        logs.forEach((log, index) => {
            const tr = document.createElement("tr");
            
            const personName = log.reported_by || 'Belirtilmedi';
            const initials = personName.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase() || 'AD';
            const typeBadge = log.maintenance_type === 'Arıza' 
                ? '<span class="badge badge-danger"><i class="fas fa-circle me-1" style="font-size:6px;"></i> Arıza</span>' 
                : '<span class="badge badge-info">Periyodik</span>';
            
            const actionText = log.action_taken ? escapeHtml(log.action_taken) : '<span class="text-muted italic" style="font-size:11px; font-style: italic;">Müdahale bekleniyor...</span>';

            tr.innerHTML = `
                <td class="text-center fw-bold">${index + 1}</td>
                <td>
                    <div class="user-cell">
                        <div class="avatar-sm bg-blue">${initials}</div>
                        <strong>${escapeHtml(personName)}</strong>
                    </div>
                </td>
                <td><span class="badge badge-info">${escapeHtml(log.machine_code || '-')}</span></td>
                <td><strong>${escapeHtml(log.machine_name || '-')}</strong></td>
                <td><span class="badge badge-purple">${escapeHtml(log.department || '-')}</span></td>
                <td>${typeBadge}</td>
                <td class="text-muted small" style="white-space: nowrap;">${escapeHtml(log.report_date_formatted || '-')}</td>
                <td style="max-width: 260px; font-size: 12px; line-height: 1.4;">${escapeHtml(log.fault_description || '')}</td>
                <td style="max-width: 220px; font-size: 12px; line-height: 1.4;">${actionText}</td>
                <td class="text-center">
                    <button class="btn-sm btn-edit-log" data-id="${log.id}">DÜZELT</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        tbody.querySelectorAll(".btn-edit-log").forEach(btn => {
            btn.addEventListener("click", () => {
                const logId = parseInt(btn.getAttribute("data-id"));
                openMaintenanceLogModal(logId);
            });
        });
    }

    // Search Bakımlar
    const logsSearchInput = id("maintenance-logs-search");
    if (logsSearchInput) {
        logsSearchInput.addEventListener("input", (e) => {
            const query = e.target.value.toLowerCase().trim();
            const filtered = maintenanceLogsData.filter(log => {
                return (log.reported_by || '').toLowerCase().includes(query) ||
                       (log.machine_code || '').toLowerCase().includes(query) ||
                       (log.machine_name || '').toLowerCase().includes(query) ||
                       (log.department || '').toLowerCase().includes(query) ||
                       (log.fault_description || '').toLowerCase().includes(query) ||
                       (log.action_taken || '').toLowerCase().includes(query);
            });
            renderMaintenanceLogsTable(filtered);
        });
    }

    // Mail Notify Button
    const btnMailNotify = id("btn-mail-notify");
    if (btnMailNotify) {
        btnMailNotify.addEventListener("click", () => {
            showToast("info", "E-Posta Bildirimi", "Bakım ekibine arıza özet e-postası başarıyla gönderildi.");
        });
    }

    // 2. LOAD MAKİNELER (MACHINES)
    async function loadMaintenanceMachines() {
        try {
            const res = await fetch("/api/maintenance/machines");
            if (!res.ok) return;
            machinesData = await res.json();
            renderMachinesTable(machinesData);
        } catch (err) {
            console.error("loadMaintenanceMachines error:", err);
        }
    }

    function renderMachinesTable(machines) {
        const tbody = id("machines-tbody");
        if (!tbody) return;
        tbody.innerHTML = "";

        if (machines.length === 0) {
            tbody.innerHTML = `<tr><td colspan="11" class="text-center text-muted py-4">Kayıtlı makine bulunamadı.</td></tr>`;
            return;
        }

        machines.forEach((m, index) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td class="text-center text-muted fw-bold">${index + 1}</td>
                <td><span class="badge badge-info">${escapeHtml(m.machine_code || '-')}</span></td>
                <td><strong>${escapeHtml(m.machine_name || '-')}</strong></td>
                <td><span class="badge badge-info">${escapeHtml(m.machine_type || '-')}</span></td>
                <td class="fw-semibold">${escapeHtml(m.company || m.firm || '-')}</td>
                <td><span class="badge badge-purple">${escapeHtml(m.machine_no || '-')}</span></td>
                <td class="text-muted small">${escapeHtml(m.machine_year || '-')}</td>
                <td class="text-muted small">${escapeHtml(m.entry_date_formatted || m.entry_date || '-')}</td>
                <td class="text-center"><span class="badge badge-secondary">${m.department_id !== null && m.department_id !== undefined ? m.department_id : '-'}</span></td>
                <td class="text-center">
                    <button class="btn-sm btn-edit-machine" data-id="${m.id}">DÜZENLE</button>
                </td>
                <td class="text-center">
                    <button class="btn-sm btn-label-machine" data-id="${m.id}">ETİKET</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        tbody.querySelectorAll(".btn-edit-machine").forEach(btn => {
            btn.addEventListener("click", () => {
                const mId = parseInt(btn.getAttribute("data-id"));
                openMachineModal(mId);
            });
        });

        tbody.querySelectorAll(".btn-label-machine").forEach(btn => {
            btn.addEventListener("click", () => {
                const mId = parseInt(btn.getAttribute("data-id"));
                openMachineLabelModal(mId);
            });
        });
    }

    // Search Makineler
    const machinesSearchInput = id("machines-search");
    if (machinesSearchInput) {
        machinesSearchInput.addEventListener("input", (e) => {
            const query = e.target.value.toLowerCase().trim();
            const filtered = machinesData.filter(m => {
                return (m.machine_code || '').toLowerCase().includes(query) ||
                       (m.machine_name || '').toLowerCase().includes(query) ||
                       (m.machine_type || '').toLowerCase().includes(query) ||
                       (m.company || '').toLowerCase().includes(query) ||
                       (m.department || '').toLowerCase().includes(query);
            });
            renderMachinesTable(filtered);
        });
    }

    // 3. LOAD YEDEK PARÇALAR (SPARE PARTS)
    async function loadMaintenanceSpareParts() {
        try {
            const res = await fetch("/api/maintenance/spare-parts");
            if (!res.ok) return;
            sparePartsData = await res.json();
            renderSparePartsTable(sparePartsData);
        } catch (err) {
            console.error("loadMaintenanceSpareParts error:", err);
        }
    }

    function renderSparePartsTable(parts) {
        const tbody = id("spare-parts-tbody");
        if (!tbody) return;
        tbody.innerHTML = "";

        if (parts.length === 0) {
            tbody.innerHTML = `<tr><td colspan="10" class="text-center text-muted py-4">Kayıtlı yedek parça bulunamadı.</td></tr>`;
            return;
        }

        parts.forEach((p, index) => {
            const tr = document.createElement("tr");
            const isLowStock = p.quantity <= p.min_stock;
            const stockBadge = isLowStock 
                ? `<span class="badge badge-danger"><i class="fas fa-exclamation-triangle me-1"></i> ${p.quantity} Adet</span>`
                : `<span class="badge badge-info">${p.quantity} Adet</span>`;

            tr.innerHTML = `
                <td class="text-center text-muted fw-bold">${index + 1}</td>
                <td><span class="badge badge-info">${escapeHtml(p.machine_type || '-')}</span></td>
                <td><strong>${escapeHtml(p.part_name || '-')}</strong></td>
                <td>${stockBadge}</td>
                <td><span class="text-muted small">${escapeHtml(p.lead_time || '-')}</span></td>
                <td><span class="text-muted small fw-bold">${p.min_stock}</span></td>
                <td><span class="text-muted small fw-bold">${p.max_stock}</span></td>
                <td class="text-muted small">${escapeHtml(p.entry_date_formatted || '-')}</td>
                <td><span class="badge badge-purple">${escapeHtml(p.accounting_code || '-')}</span></td>
                <td class="text-center">
                    <button class="btn-sm btn-edit-spare-part" data-id="${p.id}">DÜZENLE</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        tbody.querySelectorAll(".btn-edit-spare-part").forEach(btn => {
            btn.addEventListener("click", () => {
                const pId = parseInt(btn.getAttribute("data-id"));
                openSparePartModal(pId);
            });
        });
    }

    // Search Yedek Parçalar
    const sparePartsSearchInput = id("spare-parts-search");
    if (sparePartsSearchInput) {
        sparePartsSearchInput.addEventListener("input", (e) => {
            const query = e.target.value.toLowerCase().trim();
            const filtered = sparePartsData.filter(p => {
                return (p.machine_type || '').toLowerCase().includes(query) ||
                       (p.part_name || '').toLowerCase().includes(query) ||
                       (p.accounting_code || '').toLowerCase().includes(query);
            });
            renderSparePartsTable(filtered);
        });
    }

    // Export Buttons
    const btnMachinesExcel = id("btn-export-machines-excel");
    if (btnMachinesExcel) {
        btnMachinesExcel.addEventListener("click", () => {
            showToast("info", "Excel Dışa Aktar", "Makineler listesi Excel formatına dönüştürüldü ve indirildi.");
        });
    }
    const btnMachinesPdf = id("btn-export-machines-pdf");
    if (btnMachinesPdf) {
        btnMachinesPdf.addEventListener("click", () => {
            window.print();
        });
    }

    const btnSparePartsExcel = id("btn-export-spare-parts-excel");
    if (btnSparePartsExcel) {
        btnSparePartsExcel.addEventListener("click", () => {
            showToast("info", "Excel Dışa Aktar", "Yedek parçalar envanteri Excel formatına dönüştürüldü ve indirildi.");
        });
    }
    const btnSparePartsPdf = id("btn-export-spare-parts-pdf");
    if (btnSparePartsPdf) {
        btnSparePartsPdf.addEventListener("click", () => {
            window.print();
        });
    }

    // =========================================================================
    //  MODAL HANDLERS FOR BAKIM / MAKİNE / YEDEK PARÇA
    // =========================================================================

    // Add / Edit Maintenance Log Modal
    const btnAddMaintLog = id("btn-add-maintenance-log");
    if (btnAddMaintLog) {
        btnAddMaintLog.addEventListener("click", () => openMaintenanceLogModal(null));
    }

    function openMaintenanceLogModal(logId) {
        const log = logId ? maintenanceLogsData.find(item => item.id === logId) : null;
        const isEdit = !!log;

        let machineOptions = `<option value="">Seçiniz / Yazınız</option>`;
        machinesData.forEach(m => {
            const sel = (log && log.machine_code === m.machine_code) ? "selected" : "";
            machineOptions += `<option value="${m.machine_code}" data-name="${escapeHtml(m.machine_name)}" data-dept="${escapeHtml(m.department)}" ${sel}>${escapeHtml(m.machine_code)} - ${escapeHtml(m.machine_name)}</option>`;
        });

        const bodyHtml = `
            <form id="form-maintenance-log">
                <div class="mb-3">
                    <label class="form-label font-weight-bold">Arıza Bildiren Personel *</label>
                    <input type="text" class="form-control" id="log-reported-by" value="${log ? escapeHtml(log.reported_by) : ''}" required placeholder="Ad Soyad">
                </div>
                <div class="mb-3">
                    <label class="form-label font-weight-bold">Makine Seçimi / Kodu</label>
                    <select class="form-select mb-2" id="log-machine-select" onchange="
                        const opt = this.options[this.selectedIndex];
                        if(opt.value) {
                            document.getElementById('log-machine-code').value = opt.value;
                            document.getElementById('log-machine-name').value = opt.getAttribute('data-name');
                            document.getElementById('log-department').value = opt.getAttribute('data-dept');
                        }
                    ">
                        ${machineOptions}
                    </select>
                    <div class="row g-2">
                        <div class="col-6">
                            <input type="text" class="form-control form-control-sm" id="log-machine-code" value="${log ? escapeHtml(log.machine_code) : ''}" placeholder="Makine Kodu (ör: BB004)">
                        </div>
                        <div class="col-6">
                            <input type="text" class="form-control form-control-sm" id="log-machine-name" value="${log ? escapeHtml(log.machine_name) : ''}" placeholder="Makine Adı (ör: LAZER 4)">
                        </div>
                    </div>
                </div>
                <div class="mb-3">
                    <label class="form-label font-weight-bold">Bulunduğu Departman</label>
                    <input type="text" class="form-control" id="log-department" value="${log ? escapeHtml(log.department) : ''}" placeholder="ör: LAZER KESİM / MONTAJ">
                </div>
                <div class="mb-3">
                    <label class="form-label font-weight-bold">Bakım Türü</label>
                    <select class="form-select" id="log-type">
                        <option value="Arıza" ${log && log.maintenance_type === 'Arıza' ? 'selected' : ''}>Arıza</option>
                        <option value="Periyodik" ${log && log.maintenance_type === 'Periyodik' ? 'selected' : ''}>Periyodik Bakım</option>
                        <option value="Planlı" ${log && log.maintenance_type === 'Planlı' ? 'selected' : ''}>Planlı Onarım</option>
                    </select>
                </div>
                <div class="mb-3">
                    <label class="form-label font-weight-bold">Arıza Açıklaması *</label>
                    <textarea class="form-control" id="log-fault-desc" rows="3" required placeholder="Arıza detayını yazınız...">${log ? escapeHtml(log.fault_description) : ''}</textarea>
                </div>
                <div class="mb-3">
                    <label class="form-label font-weight-bold">Yapılan İşlem (Düzeltme / Onarım Detayı)</label>
                    <textarea class="form-control" id="log-action-taken" rows="2" placeholder="Yapılan müdahale ve yedek parça değişimi...">${log ? escapeHtml(log.action_taken || '') : ''}</textarea>
                </div>
            </form>
        `;

        openCustomModal(isEdit ? "Bakım Kaydını Düzenle / Düzelt" : "Yeni Arıza Bildirimi / Bakım Ekle", bodyHtml, async () => {
            const reportedBy = id("log-reported-by").value.trim();
            const machineCode = id("log-machine-code").value.trim();
            const machineName = id("log-machine-name").value.trim();
            const department = id("log-department").value.trim();
            const mType = id("log-type").value;
            const faultDesc = id("log-fault-desc").value.trim();
            const actionTaken = id("log-action-taken").value.trim();

            if (!reportedBy || !faultDesc) {
                showToast("warning", "Eksik Bilgi", "Lütfen arıza bildiren ve açıklama alanını doldurunuz.");
                return false;
            }

            const payload = {
                reported_by: reportedBy,
                machine_code: machineCode,
                machine_name: machineName,
                department: department,
                maintenance_type: mType,
                fault_description: faultDesc,
                action_taken: actionTaken,
                status: actionTaken ? "Tamamlandı" : "Açık"
            };

            const url = isEdit ? `/api/maintenance/logs/${logId}` : `/api/maintenance/logs`;
            const method = isEdit ? "PUT" : "POST";

            try {
                const res = await fetch(url, {
                    method: method,
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (res.ok && data.success) {
                    showToast("success", "Başarılı", isEdit ? "Bakım kaydı güncellendi." : "Bakım kaydı oluşturuldu.");
                    loadMaintenanceLogs();
                    return true;
                } else {
                    showToast("danger", "Hata", data.message || "İşlem başarısız.");
                    return false;
                }
            } catch (err) {
                showToast("danger", "Sunucu Hatası", err.message);
                return false;
            }
        });
    }

    // Add / Edit Machine Modal
    const btnAddMachine = id("btn-add-machine");
    if (btnAddMachine) {
        btnAddMachine.addEventListener("click", () => openMachineModal(null));
    }

    function openMachineModal(mId) {
        const m = mId ? machinesData.find(item => item.id === mId) : null;
        const isEdit = !!m;

        const bodyHtml = `
            <form id="form-machine">
                <div class="row g-2 mb-3">
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Makine Kodu *</label>
                        <input type="text" class="form-control" id="m-code" value="${m ? escapeHtml(m.machine_code || '') : ''}" required placeholder="ör: BB015">
                    </div>
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Makine Adı *</label>
                        <input type="text" class="form-control" id="m-name" value="${m ? escapeHtml(m.machine_name || '') : ''}" required placeholder="ör: LAZER 13">
                    </div>
                </div>
                <div class="row g-2 mb-3">
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Makine Türü</label>
                        <input type="text" class="form-control" id="m-type" value="${m ? escapeHtml(m.machine_type || '') : ''}" placeholder="ör: LAZER, LAMİNASYON">
                    </div>
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Makine Firması / Marka</label>
                        <input type="text" class="form-control" id="m-company" value="${m ? escapeHtml(m.company || m.firm || '') : ''}" placeholder="ör: ESER MAKİNA">
                    </div>
                </div>
                <div class="row g-2 mb-3">
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Makine No / Seri No</label>
                        <input type="text" class="form-control" id="m-no" value="${m ? escapeHtml(m.machine_no || '') : ''}" placeholder="ör: M-001">
                    </div>
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Model / Üretim Yılı</label>
                        <input type="text" class="form-control" id="m-year" value="${m ? escapeHtml(m.machine_year || '') : ''}" placeholder="ör: 2023">
                    </div>
                </div>
                <div class="row g-2 mb-3">
                    <div class="col-4">
                        <label class="form-label font-weight-bold">Yedek Makine ID</label>
                        <input type="number" class="form-control" id="m-spare-id" value="${m && m.spare_machine_id ? m.spare_machine_id : ''}" placeholder="ör: 2">
                    </div>
                    <div class="col-4">
                        <label class="form-label font-weight-bold">Departman ID</label>
                        <input type="number" class="form-control" id="m-dept-id" value="${m && m.department_id ? m.department_id : ''}" placeholder="ör: 1">
                    </div>
                    <div class="col-4">
                        <label class="form-label font-weight-bold">Kayıt Tarihi</label>
                        <input type="date" class="form-control" id="m-date" value="${m && m.entry_date ? m.entry_date : (m && m.entry_date_formatted ? m.entry_date_formatted.split('.').reverse().join('-') : '')}">
                    </div>
                </div>
            </form>
        `;

        openCustomModal(isEdit ? "Makine Bilgilerini Düzenle" : "Yeni Makine Ekle", bodyHtml, async () => {
            const code = id("m-code").value.trim();
            const name = id("m-name").value.trim();
            const type = id("m-type").value.trim();
            const company = id("m-company").value.trim();
            const mNo = id("m-no").value.trim();
            const mYear = id("m-year").value.trim();
            const spareId = id("m-spare-id").value.trim();
            const deptId = id("m-dept-id").value.trim();
            const date = id("m-date").value;

            if (!code || !name) {
                showToast("warning", "Eksik Bilgi", "Makine kodu ve adı zorunludur.");
                return false;
            }

            const payload = {
                machine_code: code,
                machine_name: name,
                machine_type: type,
                company: company,
                firm: company,
                machine_no: mNo,
                machine_year: mYear,
                spare_machine_id: spareId ? parseInt(spareId) : null,
                department_id: deptId ? parseInt(deptId) : null,
                entry_date: date
            };

            const url = isEdit ? `/api/maintenance/machines/${mId}` : `/api/maintenance/machines`;
            const method = isEdit ? "PUT" : "POST";

            try {
                const res = await fetch(url, {
                    method: method,
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (res.ok && data.success) {
                    showToast("success", "Başarılı", isEdit ? "Makine güncellendi." : "Makine kaydedildi.");
                    loadMaintenanceMachines();
                    return true;
                } else {
                    showToast("danger", "Hata", data.message || "İşlem başarısız.");
                    return false;
                }
            } catch (err) {
                showToast("danger", "Sunucu Hatası", err.message);
                return false;
            }
        });
    }

    // Machine Label Printable Modal (Etiket Basma)
    function openMachineLabelModal(mId) {
        const m = machinesData.find(item => item.id === mId);
        if (!m) return;

        const bodyHtml = `
            <div class="text-center p-3 border rounded shadow-sm" id="printable-machine-label" style="background: #ffffff; max-width: 320px; margin: 0 auto; border: 2px solid #000 !important;">
                <div class="fw-bold fs-5 text-uppercase border-bottom pb-2 mb-2" style="letter-spacing: 1px;">BURBANT AKUSTİK</div>
                <div class="row align-items-center">
                    <div class="col-8 text-start">
                        <div class="small text-muted">MAKİNE KODU:</div>
                        <div class="fw-bold fs-4 text-primary">${escapeHtml(m.machine_code)}</div>
                        <div class="small text-muted mt-1">MAKİNE ADI:</div>
                        <div class="fw-bold">${escapeHtml(m.machine_name)}</div>
                        <div class="small text-muted mt-1">DEPARTMAN:</div>
                        <div class="small fw-semibold">${escapeHtml(m.department || '-')}</div>
                    </div>
                    <div class="col-4 text-center">
                        <img src="https://api.qrserver.com/v1/create-qr-code/?size=90x90&data=${encodeURIComponent(m.machine_code)}" alt="QR Code" style="width: 80px; height: 80px;">
                    </div>
                </div>
                <div class="border-top mt-2 pt-1 text-muted" style="font-size: 9px;">Demirbaş Takip Sistemi - BURBANT ERP</div>
            </div>
            <div class="text-center mt-3">
                <button class="btn btn-primary btn-sm px-4" onclick="
                    const printContents = document.getElementById('printable-machine-label').outerHTML;
                    const win = window.open('', '', 'width=400,height=400');
                    win.document.write('<html><head><title>Makine Etiketi Yazdır</title><link rel=\"stylesheet\" href=\"https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css\"></head><body class=\"p-4 text-center\">' + printContents + '<script>window.print();window.close();</script></body></html>');
                "><i class="fas fa-print me-1"></i> Yazdır</button>
            </div>
        `;

        openCustomModal(`Makine Etiketi - ${escapeHtml(m.machine_code)}`, bodyHtml, () => true);
    }

    // Add / Edit Spare Part Modal
    const btnAddSparePart = id("btn-add-spare-part");
    if (btnAddSparePart) {
        btnAddSparePart.addEventListener("click", () => openSparePartModal(null));
    }

    function openSparePartModal(pId) {
        const p = pId ? sparePartsData.find(item => item.id === pId) : null;
        const isEdit = !!p;

        const bodyHtml = `
            <form id="form-spare-part">
                <div class="row g-2 mb-3">
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Makine Türü</label>
                        <input type="text" class="form-control" id="p-mtype" value="${p ? escapeHtml(p.machine_type) : ''}" placeholder="ör: LAZER / DİLİMLEME">
                    </div>
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Yedek Parça Adı *</label>
                        <input type="text" class="form-control" id="p-name" value="${p ? escapeHtml(p.part_name) : ''}" required placeholder="ör: BOBİN / AYNA">
                    </div>
                </div>
                <div class="row g-3 mb-3">
                    <div class="col-4">
                        <label class="form-label font-weight-bold">Mevcut Adet</label>
                        <input type="number" class="form-control" id="p-qty" value="${p ? p.quantity : 1}" min="0">
                    </div>
                    <div class="col-4">
                        <label class="form-label font-weight-bold">Min Stok</label>
                        <input type="number" class="form-control" id="p-min" value="${p ? p.min_stock : 1}" min="0">
                    </div>
                    <div class="col-4">
                        <label class="form-label font-weight-bold">Max Stok</label>
                        <input type="number" class="form-control" id="p-max" value="${p ? p.max_stock : 10}" min="1">
                    </div>
                </div>
                <div class="row g-2 mb-3">
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Temin Süresi (Gün)</label>
                        <input type="text" class="form-control" id="p-lead" value="${p ? escapeHtml(p.lead_time || '') : ''}" placeholder="ör: 5 gün">
                    </div>
                    <div class="col-6">
                        <label class="form-label font-weight-bold">Muhasebe / Stok Kodu</label>
                        <input type="text" class="form-control" id="p-acode" value="${p ? escapeHtml(p.accounting_code || '') : ''}" placeholder="ör: LEN001">
                    </div>
                </div>
                <div class="mb-3">
                    <label class="form-label font-weight-bold">Kayıt / Giriş Tarihi</label>
                    <input type="date" class="form-control" id="p-date" value="${p && p.entry_date_formatted ? p.entry_date_formatted.split('.').reverse().join('-') : ''}">
                </div>
            </form>
        `;

        openCustomModal(isEdit ? "Yedek Parça Düzenle" : "Yeni Yedek Parça Ekle", bodyHtml, async () => {
            const mtype = id("p-mtype").value.trim();
            const name = id("p-name").value.trim();
            const qty = parseInt(id("p-qty").value || 0);
            const minStk = parseInt(id("p-min").value || 1);
            const maxStk = parseInt(id("p-max").value || 10);
            const leadTime = id("p-lead").value.trim();
            const acode = id("p-acode").value.trim();
            const date = id("p-date").value;

            if (!name) {
                showToast("warning", "Eksik Bilgi", "Yedek parça adı zorunludur.");
                return false;
            }

            const payload = {
                machine_type: mtype,
                part_name: name,
                quantity: qty,
                min_stock: minStk,
                max_stock: maxStk,
                lead_time: leadTime,
                accounting_code: acode,
                entry_date: date
            };

            const url = isEdit ? `/api/maintenance/spare-parts/${pId}` : `/api/maintenance/spare-parts`;
            const method = isEdit ? "PUT" : "POST";

            try {
                const res = await fetch(url, {
                    method: method,
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (res.ok && data.success) {
                    showToast("success", "Başarılı", isEdit ? "Yedek parça güncellendi." : "Yedek parça eklendi.");
                    loadMaintenanceSpareParts();
                    return true;
                } else {
                    showToast("danger", "Hata", data.message || "İşlem başarısız.");
                    return false;
                }
            } catch (err) {
                showToast("danger", "Sunucu Hatası", err.message);
                return false;
            }
        });
    }

    // Helper modal launcher
    function openCustomModal(title, bodyHtml, onSubmitCallback) {
        const modalTitle = id("modal-title");
        const modalBody = id("modal-body");
        const modalOverlay = id("modal-overlay");
        const modalSubmit = id("modal-submit");
        const modalCancel = id("modal-cancel");
        const modalClose = id("modal-close");

        if (modalTitle) modalTitle.textContent = title;
        if (modalBody) modalBody.innerHTML = bodyHtml;
        if (modalOverlay) modalOverlay.classList.add("open");

        const closeModal = () => {
            if (modalOverlay) modalOverlay.classList.remove("open");
        };

        if (modalCancel) modalCancel.onclick = closeModal;
        if (modalClose) modalClose.onclick = closeModal;

        if (modalSubmit) {
            modalSubmit.onclick = async () => {
                if (onSubmitCallback) {
                    const ok = await onSubmitCallback();
                    if (ok) closeModal();
                } else {
                    closeModal();
                }
            };
        }
    }

    // Helper HTML escaper
    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    // Helper document.getElementById shorthand
    function id(name) {
        return document.getElementById(name);
    }

    // Pre-load machines list so options are available
    loadMaintenanceMachines();
});

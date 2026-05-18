const FavaImportManager = {
    init() {
        // Root elements
        const queueSection = document.getElementById('fim-select');
        const progressSection = document.getElementById('fim-progress');

        const dropzone = document.getElementById('fim-dropzone');
        const fileInput = document.getElementById('fim-file-input');
        const table = document.getElementById('fim-files-table');
        const tbody = table ? table.querySelector('tbody') : null;
        const emptyState = document.getElementById('fim-empty-state');
        const cleatButton = document.getElementById('fim-btn-clear');
        const btnAnalyze = document.getElementById('fim-btn-analyze');

        const progressFill = document.getElementById('fim-progress-fill');
        const progressCount = document.getElementById('fim-progress-count');
        const progressTotal = document.getElementById('fim-progress-total');
        const progressState = document.getElementById('fim-progress-state');

        // Guards – only run on this report page
        if (!dropzone || !fileInput || !tbody || !emptyState || !cleatButton || !btnAnalyze) {
            return;
        }

        if (dropzone.dataset.initialized === '1') {
            return;
        }

        dropzone.dataset.initialized = '1';

        // Global state
        let idSeq = 0;

        const State = Object.freeze({
            SELECT: Symbol('SELECT'),
            ANALYZING: Symbol('ANALYZING'),
            REVIEW: Symbol('REVIEW'),
            IMPORTING: Symbol('IMPORTING'),
        })

        /**
         * @typedef {Object} Store
         * @property {State} state
         * @property {Set<str>} knownHashes
         * @property {{id:string, file:File, name:string, size:number, hash:string}[]} queue
         * @property {{total:number, processed:number, failedTicks:number}} progress
         * */
        const store = {
            state: State.SELECT,

            queue: [],
            knownHashes: new Set(),

            progress: null,

            analysis: null,
        }

        function updateState(updateFn) {
            updateFn(store);
            rerender();
        }

        function rerender() {
            switchVisibleSection(store.state);

            switch (store.state) {
                case State.SELECT:
                    renderSelectScreen();
                    break;
                case State.ANALYZING:
                    renderAnalyzingScreen();
                    break;
            }
        }

        // =========================================================
        // Helpers
        // =========================================================
        const SECTION_ROOTS = [queueSection, progressSection];

        /** @param {State} state **/
        const switchVisibleSection = (state) => {
            let visibleSection = null;
            switch (state) {
                case State.SELECT:
                    visibleSection = queueSection;
                    break;
                case State.ANALYZING:
                    visibleSection = progressSection;
                    break;
            }

            for (const root of SECTION_ROOTS) {
                if (root !== visibleSection) {
                    root.style.display = 'none';
                }
            }

            if (visibleSection) {
                visibleSection.style.display = 'block';
            }
        }

        const makeId = () => `q${Date.now().toString(36)}_${(idSeq++).toString(36)}`;
        const fmtSize = (bytes) => {
            const units = ['B', 'KB', 'MB', 'GB'];

            let i = 0;
            let val = bytes;

            while (val >= 1024 && i < units.length - 1) {
                val /= 1024;
                i++;
            }

            return `${val.toFixed(val < 10 && i > 0 ? 1 : 0)} ${units[i]}`;
        };
        const toHex = (buffer) => {
            return [...new Uint8Array(buffer)]
                .map(b => b.toString(16).padStart(2, '0'))
                .join("");
        }

        /** @param {File} file **/
        const getHash = async (file) => {
            const fileData = await file.arrayBuffer();

            let newFileHashBuffer = await window.crypto.subtle.digest(
                "SHA-256",
                fileData
            );

            return toHex(newFileHashBuffer);
        }

        /** @param {string} fileHash **/
        const isDuplicate = (fileHash) => {
            return store.knownHashes.has(fileHash);
        };

        // Rendering
        function renderSelectScreen() {
            tbody.innerHTML = '';

            if (store.queue.length === 0) {
                emptyState.style.display = 'block';
            } else {
                emptyState.style.display = 'none';
                for (const item of store.queue) {
                    const tr = document.createElement('tr');

                    // Name
                    const nameTd = document.createElement('td');
                    nameTd.title = item.name;
                    nameTd.textContent = item.name;

                    // Size
                    const sizeTd = document.createElement('td');
                    sizeTd.textContent = fmtSize(item.size);

                    // Actions
                    const actionsTd = document.createElement('td');
                    const removeButton = document.createElement('button');
                    removeButton.className = 'fim-action-link';
                    removeButton.type = 'button';
                    removeButton.dataset.action = 'remove';
                    removeButton.dataset.id = item.id;
                    removeButton.setAttribute('aria-label', 'Remove');
                    removeButton.textContent = 'Remove';
                    actionsTd.appendChild(removeButton);

                    tr.appendChild(nameTd);
                    tr.appendChild(sizeTd);
                    tr.appendChild(actionsTd);

                    tbody.appendChild(tr);
                }
            }

            cleatButton.disabled = store.queue.length === 0;
            btnAnalyze.disabled = store.queue.length === 0;
        }

        function renderAnalyzingScreen() {
            const total = store.progress?.total ?? 0;
            const processed = Math.min(store.progress?.processed ?? 0, total);
            const percent = total > 0 ? Math.round((processed / total) * 100) : 0;

            progressTotal.textContent = String(total);
            progressCount.textContent = String(processed);
            progressFill.style.width = `${percent}%`;
            progressState.textContent = processed >= total && total > 0 ? 'done' : 'processing';

            cleatButton.disabled = true;
            btnAnalyze.disabled = true;
        }


        // =========================================================
        // Queue operations
        // =========================================================

        async function addFiles(fileList) {
            const files = Array.from(fileList || []);

            console.debug('[FIM] Adding files:', files.length);
            const prepared = await Promise.all(
                files.map(async (file) => {
                    const hash = await getHash(file);

                    return {
                        id: makeId(),
                        file,
                        name: file.name,
                        size: file.size,
                        hash,
                    };
                })
            );

            updateState((draft) => {
                for (const item of prepared) {
                    if (isDuplicate(item.hash)) {
                        console.debug(
                            '[FIM] Duplicate skipped:',
                            item.name
                        );

                        continue;
                    }

                    draft.knownHashes.add(item.hash);
                    draft.queue.push(item);
                }
            });
        }

        function clearQueue() {
            updateState((draft) => {
                draft.knownHashes = new Set();
                draft.queue = [];
            })
        }

        function removeById(id) {
            updateState((draft) => {
                const idx = draft.queue.findIndex(
                    (it) => it.id === id
                );

                if (idx === -1) {
                    return;
                }

                const [removed] = draft.queue.splice(idx, 1);
                if (removed) {
                    draft.knownHashes.delete(removed.hash);
                }
            });
        }

        // =========================================================
        // Analyze: POST /upload and poll /status/<id>
        // =========================================================

        const ENDPOINTS = {
            upload: 'upload',
            status: 'status',
            pollMs: 3000,
        };

        async function startAnalyze() {
            if (!store.queue.length) return;

            const form = new FormData();
            store.queue.forEach((item, idx) => {
                form.append('file', item.file, item.name);
            });

            let total = store.queue.length;

            try {
                const resp = await fetch(
                    ENDPOINTS.upload,
                    {
                        method: 'POST',
                        body: form
                    });

                if (!resp.ok) {
                    throw new Error(`Upload failed: ${resp.status}`);
                }
            } catch (err) {
                console.warn('[FIM] POST /upload failed, switching to mock mode:', err);
            }

            updateState(d => {
                d.state = State.ANALYZING;
                d.progress = {total, processed: 0, failedTicks: 0};
            });

            startPolling();
        }


        function startPolling() {
            const tick = async () => {
                const prog = store.progress;
                if (!prog) return;

                try {
                    const url = ENDPOINTS.status;

                    const resp = await fetch(url, {method: 'GET', headers: {'Accept': 'application/json'}});
                    if (!resp.ok) {
                        throw new Error(`status ${resp.status}`);
                    }

                    const data = await resp.json();
                    const total = data.total_files;
                    const processed = data.processed_files;
                    const state = data.state;
                    updateState(state => {
                        state.progress.total = total;
                        state.progress.processed = processed;
                        state.progress.failedTicks = 0;
                    });
                    if (state !== 'done' && state !== 'error') {
                        setTimeout(tick, ENDPOINTS.pollMs);
                    }
                } catch (e) {
                    console.warn('[FIM] GET /status failed, falling back to mock tick once');
                    updateState(state => {
                        state.progress.failedTicks++;
                    });
                    if (store.progress.failedTicks <= 5) {
                        setTimeout(tick, ENDPOINTS.pollMs);
                    }
                }
            };

            tick()
                .then();
        }

        // Events
        dropzone.addEventListener('click', () => {
            fileInput.click()
        });
        dropzone.addEventListener('dragenter', (e) => {
            e.preventDefault();
            e.stopPropagation();

            dropzone.classList.add('dragover');
        });
        dropzone.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.stopPropagation();

            e.dataTransfer.dropEffect = 'copy';
            dropzone.classList.add('dragover');
        });
        dropzone.addEventListener('dragleave', () => {
            dropzone.classList.remove('dragover')
        });
        dropzone.addEventListener('drop', async (e) => {
            e.preventDefault();
            e.stopPropagation();

            dropzone.classList.remove('dragover');

            const dataTransfer = e.dataTransfer;
            if (!dataTransfer) {
                return;
            }

            const files = Array.from(dataTransfer.files || []);
            await addFiles(files);
        });

        fileInput.addEventListener('change', async (e) => {
            const input = e.target;

            const files = input?.files
                ? Array.from(input.files)
                : [];

            if (files.length > 0) {
                await addFiles(files);
            }

            if (input) {
                input.value = '';
            }
        });

        cleatButton.addEventListener('click', () => {
            clearQueue()
        });

        btnAnalyze.addEventListener('click', (e) => {
            e.preventDefault();
            if (!store.queue.length) return;
            startAnalyze()
                .then();
        });

        tbody.addEventListener('click', (e) => {
            const target = e.target;

            if (
                target &&
                target.matches('button[data-action="remove"]')
            ) {
                const id = target.getAttribute('data-id');
                if (id) {
                    removeById(id);
                }
            }
        });

        // Initial render
        rerender();
    }
};

export default FavaImportManager;
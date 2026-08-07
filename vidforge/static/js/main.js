document.addEventListener('DOMContentLoaded', () => {
    // Elements
    const toggleAdvancedBtn = document.getElementById('toggle-advanced');
    const advancedSettings = document.getElementById('advanced-settings');
    const formatJsonBtn = document.getElementById('format-json');
    const uploadJsonBtn = document.getElementById('upload-json');
    const scriptFileUpload = document.getElementById('script-file-upload');
    const scriptEditor = document.getElementById('script-editor');
    const generateBtn = document.getElementById('generate-btn');
    const modal = document.getElementById('result-modal');
    const closeModalBtn = document.getElementById('close-modal');
    
    const viewProcessing = document.getElementById('processing-view');
    const viewSuccess = document.getElementById('success-view');
    const viewError = document.getElementById('error-view');
    
    // API Key Persistence
    const pexelsKeyInput = document.getElementById('pexels-key');
    if (localStorage.getItem('vidforge_pexels_key')) {
        pexelsKeyInput.value = localStorage.getItem('vidforge_pexels_key');
    }
    pexelsKeyInput.addEventListener('input', (e) => {
        localStorage.setItem('vidforge_pexels_key', e.target.value);
    });
    
    // Voice Dropdown Logic
    const voices = [
        // English (Global)
        { id: 'en-US-ChristopherNeural', name: 'Christopher (US Male)' },
        { id: 'en-US-JennyNeural', name: 'Jenny (US Female)' },
        { id: 'en-US-GuyNeural', name: 'Guy (US Male)' },
        { id: 'en-US-AriaNeural', name: 'Aria (US Female)' },
        { id: 'en-US-SteffanNeural', name: 'Steffan (US Male)' },
        { id: 'en-GB-SoniaNeural', name: 'Sonia (UK Female)' },
        { id: 'en-GB-RyanNeural', name: 'Ryan (UK Male)' },
        { id: 'en-AU-NatashaNeural', name: 'Natasha (AU Female)' },
        { id: 'en-AU-WilliamNeural', name: 'William (AU Male)' },
        { id: 'en-IN-NeerjaNeural', name: 'Neerja (IN English Female)' },
        { id: 'en-IN-PrabhatNeural', name: 'Prabhat (IN English Male)' },
        
        // Hindi
        { id: 'hi-IN-SwaraNeural', name: 'Swara (Hindi Female)' },
        { id: 'hi-IN-MadhurNeural', name: 'Madhur (Hindi Male)' },
        
        // Spanish
        { id: 'es-ES-ElviraNeural', name: 'Elvira (Spain Female)' },
        { id: 'es-ES-AlvaroNeural', name: 'Alvaro (Spain Male)' },
        { id: 'es-MX-DaliaNeural', name: 'Dalia (Mexico Female)' },
        { id: 'es-MX-JorgeNeural', name: 'Jorge (Mexico Male)' },
        
        // French
        { id: 'fr-FR-DeniseNeural', name: 'Denise (France Female)' },
        { id: 'fr-FR-HenriNeural', name: 'Henri (France Male)' },
        
        // German
        { id: 'de-DE-KatjaNeural', name: 'Katja (Germany Female)' },
        { id: 'de-DE-ConradNeural', name: 'Conrad (Germany Male)' },
        
        // Japanese
        { id: 'ja-JP-NanamiNeural', name: 'Nanami (Japan Female)' },
        { id: 'ja-JP-KeitaNeural', name: 'Keita (Japan Male)' },
        
        // Chinese (Mandarin)
        { id: 'zh-CN-XiaoxiaoNeural', name: 'Xiaoxiao (China Female)' },
        { id: 'zh-CN-YunxiNeural', name: 'Yunxi (China Male)' },
        
        // Portuguese
        { id: 'pt-BR-FranciscaNeural', name: 'Francisca (Brazil Female)' },
        { id: 'pt-BR-AntonioNeural', name: 'Antonio (Brazil Male)' },
        
        // Italian
        { id: 'it-IT-ElsaNeural', name: 'Elsa (Italy Female)' },
        { id: 'it-IT-DiegoNeural', name: 'Diego (Italy Male)' },
        
        // Arabic
        { id: 'ar-SA-ZariyahNeural', name: 'Zariyah (Arabic Female)' },
        { id: 'ar-SA-HamedNeural', name: 'Hamed (Arabic Male)' },
        
        // Russian
        { id: 'ru-RU-SvetlanaNeural', name: 'Svetlana (Russia Female)' },
        { id: 'ru-RU-DmitryNeural', name: 'Dmitry (Russia Male)' },
        
        // Korean
        { id: 'ko-KR-SunHiNeural', name: 'SunHi (Korea Female)' },
        { id: 'ko-KR-InJoonNeural', name: 'InJoon (Korea Male)' }
    ];

    const voiceSearch = document.getElementById('voice-search');
    const voiceList = document.getElementById('voice-list');
    const ttsVoiceHidden = document.getElementById('tts-voice');
    const dropdownContainer = document.getElementById('voice-dropdown');

    // Populate initially
    function renderVoices(filterText = '') {
        voiceList.innerHTML = '';
        const filtered = voices.filter(v => v.name.toLowerCase().includes(filterText.toLowerCase()));
        
        if (filtered.length === 0) {
            voiceList.innerHTML = '<li style="color:var(--text-secondary);cursor:default;">No voices found</li>';
            return;
        }

        filtered.forEach(v => {
            const li = document.createElement('li');
            li.textContent = v.name;
            li.dataset.value = v.id;
            li.addEventListener('click', () => {
                ttsVoiceHidden.value = v.id;
                voiceSearch.value = v.name;
                voiceList.classList.remove('open');
            });
            voiceList.appendChild(li);
        });
    }

    renderVoices();
    // Default selection text
    voiceSearch.value = voices[0].name;

    voiceSearch.addEventListener('focus', () => {
        voiceSearch.value = ''; // clear for searching
        renderVoices();
        voiceList.classList.add('open');
    });

    voiceSearch.addEventListener('input', (e) => {
        renderVoices(e.target.value);
    });

    // Close dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!dropdownContainer.contains(e.target)) {
            voiceList.classList.remove('open');
            // Revert text to selected if left blank or arbitrary
            const selected = voices.find(v => v.id === ttsVoiceHidden.value);
            if (selected) {
                voiceSearch.value = selected.name;
            }
        }
    });
    
    // Toggle Advanced Settings
    toggleAdvancedBtn.addEventListener('click', () => {
        const isOpen = advancedSettings.classList.contains('open');
        if (isOpen) {
            advancedSettings.classList.remove('open');
            toggleAdvancedBtn.innerHTML = 'Advanced Settings <i class="ph ph-caret-down"></i>';
        } else {
            advancedSettings.classList.add('open');
            toggleAdvancedBtn.innerHTML = 'Advanced Settings <i class="ph ph-caret-up"></i>';
        }
    });

    // Format JSON
    formatJsonBtn.addEventListener('click', () => {
        try {
            const parsed = JSON.parse(scriptEditor.value);
            scriptEditor.value = JSON.stringify(parsed, null, 2);
            formatJsonBtn.innerHTML = '<i class="ph ph-check"></i> Formatted';
            setTimeout(() => {
                formatJsonBtn.innerHTML = '<i class="ph ph-magic-wand"></i> Format';
            }, 2000);
        } catch (e) {
            alert('Invalid JSON! Please check for syntax errors.');
        }
    });

    // Upload JSON
    uploadJsonBtn.addEventListener('click', () => {
        scriptFileUpload.click();
    });

    scriptFileUpload.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (!file) return;
        
        const reader = new FileReader();
        reader.onload = (event) => {
            try {
                const parsed = JSON.parse(event.target.result);
                scriptEditor.value = JSON.stringify(parsed, null, 2);
                syncJsonToVisual();
            } catch (err) {
                alert('The uploaded file does not contain valid JSON.');
            }
        };
        reader.readAsText(file);
        scriptFileUpload.value = ''; // reset so same file can be uploaded again
    });

    // Visual Editor Elements
    const viewVisualBtn = document.getElementById('view-visual');
    const viewJsonBtn = document.getElementById('view-json');
    const visualContainer = document.getElementById('visual-editor-container');
    const jsonContainer = document.getElementById('json-editor-container');
    const sceneListContainer = document.getElementById('scene-cards-list');
    const addSceneBtn = document.getElementById('add-scene-btn');
    const loadExampleBtn = document.getElementById('load-example');

    let currentScenes = [];

    function syncJsonToVisual() {
        try {
            const parsed = JSON.parse(scriptEditor.value);
            currentScenes = parsed.scenes || [];
            renderVisualEditor();
        } catch (e) {
            console.warn("Invalid JSON, cannot sync to visual editor.");
        }
    }

    function syncVisualToJson() {
        const scriptData = { scenes: currentScenes };
        scriptEditor.value = JSON.stringify(scriptData, null, 2);
    }

    function renderVisualEditor() {
        sceneListContainer.innerHTML = '';
        currentScenes.forEach((scene, index) => {
            const card = document.createElement('div');
            card.className = 'scene-card';
            
            card.innerHTML = `
                <div class="scene-card-header">
                    <span>Scene ${index + 1}</span>
                    <div class="scene-card-actions">
                        <button type="button" onclick="deleteScene(${index})" title="Delete Scene"><i class="ph ph-trash"></i></button>
                    </div>
                </div>
                <div>
                    <label>Background Keyword</label>
                    <input type="text" class="scene-input" value="${scene.keyword || ''}" oninput="updateScene(${index}, 'keyword', this.value)" placeholder="e.g. cinematic glowing forest">
                </div>
                <div>
                    <label>Narration Text</label>
                    <textarea class="scene-input" oninput="updateScene(${index}, 'text', this.value)" placeholder="Text to be spoken...">${scene.text || ''}</textarea>
                </div>
            `;
            sceneListContainer.appendChild(card);
        });
    }

    window.deleteScene = function(index) {
        currentScenes.splice(index, 1);
        renderVisualEditor();
        syncVisualToJson();
    };

    window.updateScene = function(index, field, value) {
        currentScenes[index][field] = value;
        syncVisualToJson();
    };

    addSceneBtn.addEventListener('click', () => {
        currentScenes.push({ keyword: "", text: "" });
        renderVisualEditor();
        syncVisualToJson();
        
        // scroll to bottom
        setTimeout(() => {
            sceneListContainer.scrollTop = sceneListContainer.scrollHeight;
        }, 10);
    });

    viewVisualBtn.addEventListener('click', () => {
        viewVisualBtn.classList.add('active');
        viewJsonBtn.classList.remove('active');
        visualContainer.classList.remove('hidden');
        jsonContainer.classList.add('hidden');
        addSceneBtn.style.display = 'inline-block';
        formatJsonBtn.style.display = 'none';
        syncJsonToVisual();
    });

    viewJsonBtn.addEventListener('click', () => {
        viewJsonBtn.classList.add('active');
        viewVisualBtn.classList.remove('active');
        jsonContainer.classList.remove('hidden');
        visualContainer.classList.add('hidden');
        addSceneBtn.style.display = 'none';
        formatJsonBtn.style.display = 'inline-block';
        syncVisualToJson();
    });

    // Load template
    loadExampleBtn.addEventListener('click', async () => {
        try {
            const res = await fetch('/api/templates');
            const data = await res.json();
            if (data.example) {
                scriptEditor.value = JSON.stringify(data.example, null, 2);
                syncJsonToVisual();
            } else {
                alert("Could not load template.");
            }
        } catch (e) {
            alert("Error loading template: " + e.message);
        }
    });

    // Initial Sync
    syncJsonToVisual();


    // BGM File Upload Handler
    let uploadedBgMusicPath = '';
    const bgMusicFileInput = document.getElementById('bg-music-file');
    const bgMusicName = document.getElementById('bg-music-name');
    
    if (bgMusicFileInput) {
        bgMusicFileInput.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (!file) {
                uploadedBgMusicPath = '';
                bgMusicName.textContent = 'No file selected';
                return;
            }
            bgMusicName.textContent = 'Uploading...';
            const formData = new FormData();
            formData.append('file', file);
            try {
                const res = await fetch('/api/upload_music', { method: 'POST', body: formData });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Upload failed');
                uploadedBgMusicPath = data.path;
                bgMusicName.textContent = data.filename;
            } catch (err) {
                bgMusicName.textContent = 'Upload failed!';
                uploadedBgMusicPath = '';
                alert('Failed to upload music: ' + err.message);
            }
        });
    }

    // Handle Generation
    generateBtn.addEventListener('click', async () => {
        const pexelsKey = document.getElementById('pexels-key').value;
        const scriptRaw = scriptEditor.value;
        let scriptData;

        try {
            scriptData = JSON.parse(scriptRaw);
        } catch (e) {
            alert('Invalid JSON in Script editor!');
            return;
        }

        // Configuration
        const config = {
            pexels_key: pexelsKey,
            tts_voice: document.getElementById('tts-voice').value,
            font_color: document.getElementById('font-color').value,
            fps: document.getElementById('fps').value,
            media_type: document.getElementById('media-type').value,
            tts_rate: document.getElementById('tts-rate').value,
            tts_pitch: document.getElementById('tts-pitch').value,
            bg_music_path: uploadedBgMusicPath,
            bg_music_volume: document.getElementById('bg-volume').value,
            font_size: document.getElementById('font-size').value,
            stroke_width: document.getElementById('stroke-width').value,
            words_per_subtitle: document.getElementById('words-per-sub').value,
            text_box_opacity: document.getElementById('text-box-opacity').value,
            bg_color_filter: document.getElementById('bg-darkness').value
        };

        // Show Modal Processing
        modal.classList.add('active');
        viewProcessing.classList.remove('hidden');
        viewSuccess.classList.add('hidden');
        viewError.classList.add('hidden');
        document.getElementById('status-text').textContent = 'Fetching assets and rendering frames.';

        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ...config, script: scriptData })
            });

            const data = await response.json();
            if (!response.ok) throw new Error(data.error || 'Server error occurred');

            pollStatus(data.job_id);
        } catch (e) {
            showError(e.message);
        }
    });

    // ==========================================
    // Tab Switching: Single / Bulk
    // ==========================================
    const tabSingle = document.getElementById('tab-single');
    const tabBulk = document.getElementById('tab-bulk');
    const panelSingle = document.getElementById('panel-single');
    const panelBulk = document.getElementById('panel-bulk');

    if (tabSingle && tabBulk) {
        tabSingle.addEventListener('click', () => {
            tabSingle.classList.add('active');
            tabBulk.classList.remove('active');
            panelSingle.classList.remove('hidden');
            panelBulk.classList.add('hidden');
        });
        tabBulk.addEventListener('click', () => {
            tabBulk.classList.add('active');
            tabSingle.classList.remove('active');
            panelBulk.classList.remove('hidden');
            panelSingle.classList.add('hidden');
        });
    }

    // ==========================================
    // Bulk Generation: Drag & Drop + File List
    // ==========================================
    const bulkDropZone = document.getElementById('bulk-drop-zone');
    const bulkInput = document.getElementById('bulk-upload-input');
    const bulkBrowseLink = document.getElementById('bulk-browse-link');
    const bulkFileList = document.getElementById('bulk-file-list');
    const bulkFilesUl = document.getElementById('bulk-files-ul');
    const bulkFileCount = document.getElementById('bulk-file-count');
    const bulkClearBtn = document.getElementById('bulk-clear-btn');
    const bulkGenerateBtn = document.getElementById('bulk-generate-btn');
    
    let bulkScripts = []; // { name, data }

    function updateBulkUI() {
        if (bulkScripts.length > 0) {
            bulkFileList.classList.remove('hidden');
            bulkGenerateBtn.classList.remove('hidden');
            bulkFileCount.textContent = `${bulkScripts.length} file${bulkScripts.length > 1 ? 's' : ''} ready`;
            bulkFilesUl.innerHTML = '';
            bulkScripts.forEach((s, idx) => {
                const li = document.createElement('li');
                li.innerHTML = `<i class="ph ph-file-text"></i> <span>${s.name}</span>`;
                bulkFilesUl.appendChild(li);
            });
        } else {
            bulkFileList.classList.add('hidden');
            bulkGenerateBtn.classList.add('hidden');
        }
    }

    async function addBulkFiles(filesList) {
        for (const file of filesList) {
            if (!file.name.endsWith('.json')) {
                alert(`Skipped "${file.name}" — only .json files are supported.`);
                continue;
            }
            try {
                const text = await file.text();
                const data = JSON.parse(text);
                bulkScripts.push({ name: file.name, data });
            } catch (err) {
                alert(`Invalid JSON in "${file.name}": ${err.message}`);
            }
        }
        updateBulkUI();
    }

    if (bulkDropZone) {
        // Browse link click
        bulkBrowseLink.addEventListener('click', (e) => {
            e.preventDefault();
            bulkInput.click();
        });
        
        // Also click the whole drop zone
        bulkDropZone.addEventListener('click', () => bulkInput.click());

        bulkInput.addEventListener('change', (e) => {
            addBulkFiles(Array.from(e.target.files));
            bulkInput.value = '';
        });

        // Drag & Drop
        bulkDropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            bulkDropZone.classList.add('drag-over');
        });
        bulkDropZone.addEventListener('dragleave', () => {
            bulkDropZone.classList.remove('drag-over');
        });
        bulkDropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            bulkDropZone.classList.remove('drag-over');
            addBulkFiles(Array.from(e.dataTransfer.files));
        });
    }

    if (bulkClearBtn) {
        bulkClearBtn.addEventListener('click', () => {
            bulkScripts = [];
            updateBulkUI();
        });
    }

    if (bulkGenerateBtn) {
        bulkGenerateBtn.addEventListener('click', async () => {
            if (bulkScripts.length === 0) return;
            
            const pexelsKey = document.getElementById('pexels-key').value;
            const config = {
                pexels_key: pexelsKey,
                tts_voice: document.getElementById('tts-voice').value,
                font_color: document.getElementById('font-color').value,
                fps: document.getElementById('fps').value,
                media_type: document.getElementById('media-type').value,
                tts_rate: document.getElementById('tts-rate').value,
                tts_pitch: document.getElementById('tts-pitch').value,
                bg_music_path: uploadedBgMusicPath,
                bg_music_volume: document.getElementById('bg-volume').value,
                font_size: document.getElementById('font-size').value,
                stroke_width: document.getElementById('stroke-width').value,
                words_per_subtitle: document.getElementById('words-per-sub').value,
                text_box_opacity: document.getElementById('text-box-opacity').value,
                bg_color_filter: document.getElementById('bg-darkness').value
            };
            
            modal.classList.add('active');
            viewProcessing.classList.remove('hidden');
            viewSuccess.classList.add('hidden');
            viewError.classList.add('hidden');
            document.getElementById('status-text').textContent = `Starting bulk generation of ${bulkScripts.length} videos...`;
            
            try {
                const response = await fetch('/api/generate_bulk', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ...config, scripts: bulkScripts.map(s => s.data) })
                });

                const data = await response.json();
                if (!response.ok) throw new Error(data.error || 'Server error occurred');

                pollStatus(data.job_id);
            } catch (err) {
                showError(err.message);
            }
        });
    }

    // Close Modal
    closeModalBtn.addEventListener('click', () => {
        modal.classList.remove('active');
        // Stop video if playing
        const video = document.getElementById('result-video');
        if(video) video.pause();
    });

    // Status Polling
    async function pollStatus(jobId) {
        try {
            const response = await fetch(`/api/status/${jobId}`);
            const data = await response.json();

            if (data.status === 'completed') {
                showSuccess(data.video_url);
            } else if (data.status === 'completed_bulk') {
                showSuccessBulk(data.results);
            } else if (data.status === 'failed') {
                showError(data.error);
            } else {
                // Update UI for bulk progress
                if (data.progress) {
                    document.getElementById('status-text').textContent = `Rendering video ${data.progress}...`;
                }
                // Keep polling every 2 seconds
                setTimeout(() => pollStatus(jobId), 2000);
            }
        } catch (e) {
            showError('Lost connection to server while polling status.');
        }
    }

    function showSuccess(videoUrl) {
        viewProcessing.classList.add('hidden');
        viewError.classList.add('hidden');
        viewSuccess.classList.remove('hidden');

        const video = document.getElementById('result-video');
        if (videoUrl) {
            video.src = videoUrl;
            video.style.display = 'block';
        } else {
            video.style.display = 'none';
        }
        
        const downloadBtn = document.getElementById('download-btn');
        if (downloadBtn && videoUrl) downloadBtn.href = videoUrl;
    }
    
    function showSuccessBulk(results) {
        viewProcessing.classList.add('hidden');
        viewError.classList.add('hidden');
        viewSuccess.classList.remove('hidden');
        
        const video = document.getElementById('result-video');
        video.style.display = 'none';
        
        const successMsg = document.querySelector('.success-view p');
        successMsg.textContent = `Successfully rendered ${results.filter(r => r.status === 'success').length} videos! They are saved in your vidforge_output folder.`;
        
        const downloadBtn = document.getElementById('download-btn');
        if (downloadBtn) downloadBtn.style.display = 'none';
    }

    function showError(msg) {
        viewProcessing.classList.add('hidden');
        viewSuccess.classList.add('hidden');
        viewError.classList.remove('hidden');

        document.getElementById('error-message').textContent = msg;
    }
});

import {
	App,
	MarkdownView,
	Modal,
	Notice,
	Plugin,
	PluginSettingTab,
	Setting,
	TFile,
	normalizePath,
	requestUrl,
} from "obsidian";

type TutorMode = "tutor" | "quiz" | "study-plan";

interface TutorPluginSettings {
	serviceUrl: string;
	outputFolder: string;
	includeWholeNoteWhenNoSelection: boolean;
	allowCloudFallback: boolean;
	maxAttachmentBytes: number;
}

interface SyncedDocument {
	path: string;
	title?: string;
	content: string;
	frontmatter: Record<string, unknown>;
	tags: string[];
	links: string[];
	attachments: string[];
	source_type: "note" | "canvas";
}

interface AttachmentPayload {
	name: string;
	media_type: string;
	base64_content: string;
	size_bytes: number;
}

interface TutorSource {
	path: string;
	title: string;
	excerpt: string;
	score: number;
}

interface TutorResponse {
	summary: string;
	answer_markdown: string;
	sources: TutorSource[];
	follow_up_questions: string[];
	practice_tasks: string[];
	safety_flags: string[];
	provider: string;
	fallback_used: boolean;
}

const DEFAULT_SETTINGS: TutorPluginSettings = {
	serviceUrl: "http://127.0.0.1:8123",
	outputFolder: "Tutor Sessions",
	includeWholeNoteWhenNoSelection: true,
	allowCloudFallback: false,
	maxAttachmentBytes: 2_000_000,
};

const WIKILINK_PATTERN = /\[\[([^\]|#]+)[^\]]*]]/g;
const EMBED_PATTERN = /!\[\[([^\]|#]+)[^\]]*]]/g;
const MARKDOWN_MEDIA_PATTERN = /!\[[^\]]*]\(([^)]+)\)/g;
const INLINE_TAG_PATTERN = /(^|\s)#([a-zA-Z][\w/-]+)/g;

export default class OfflineTutorPlugin extends Plugin {
	settings!: TutorPluginSettings;

	async onload(): Promise<void> {
		await this.loadSettings();

		this.addCommand({
			id: "sync-vault",
			name: "Sync vault to tutor index",
			callback: async () => {
				await this.syncVaultToTutor();
			},
		});

		this.addCommand({
			id: "ask-current-note",
			name: "Ask tutor about current note",
			callback: async () => {
				await this.askTutor("tutor");
			},
		});

		this.addCommand({
			id: "generate-quiz",
			name: "Generate quiz from current note",
			callback: async () => {
				await this.askTutor("quiz");
			},
		});

		this.addCommand({
			id: "generate-study-plan",
			name: "Generate study plan from current note",
			callback: async () => {
				await this.askTutor("study-plan");
			},
		});

		this.addSettingTab(new OfflineTutorSettingTab(this.app, this));
	}

	async loadSettings(): Promise<void> {
		this.settings = Object.assign({}, DEFAULT_SETTINGS, await this.loadData());
	}

	async saveSettings(): Promise<void> {
		await this.saveData(this.settings);
	}

	private getActiveMarkdownView(): MarkdownView | null {
		return this.app.workspace.getActiveViewOfType(MarkdownView);
	}

	private async syncVaultToTutor(): Promise<void> {
		try {
			const files = this.app.vault
				.getFiles()
				.filter((file) => file.extension === "md" || file.extension === "canvas");
			if (files.length === 0) {
				new Notice("No markdown or canvas files found in the current vault.");
				return;
			}

			new Notice(`Syncing ${files.length} files to the tutor index...`);

			const documents: SyncedDocument[] = [];
			for (const file of files) {
				const content = await this.app.vault.cachedRead(file);
				const frontmatter = file.extension === "md" ? parseFrontmatter(content) : {};
				documents.push({
					path: file.path,
					title: asString(frontmatter.title) ?? file.basename,
					content,
					frontmatter,
					tags: extractTags(content, frontmatter),
					links: extractLinks(content),
					attachments: extractAttachments(content),
					source_type: file.extension === "canvas" ? "canvas" : "note",
				});
			}

			const response = await this.postJson<{ document_count: number; chunk_count: number }>("/sync", {
				documents,
			});
			new Notice(`Tutor sync complete: ${response.document_count} docs, ${response.chunk_count} chunks.`);
		} catch (error) {
			new Notice(renderError(error));
		}
	}

	private async askTutor(mode: TutorMode): Promise<void> {
		const view = this.getActiveMarkdownView();
		const file = view?.file;
		if (!view || !file) {
			new Notice("Open a note before asking the tutor.");
			return;
		}

		const question = await this.promptForQuestion(mode, file.basename);
		if (!question) {
			return;
		}

		try {
			const content = await this.app.vault.cachedRead(file);
			const selection = view.editor?.getSelection() ?? "";
			const noteText = selection.trim()
				? content
				: this.settings.includeWholeNoteWhenNoSelection
					? content
					: "";
			const attachments = await this.collectAttachmentPayloads(file, content);

			new Notice("Sending request to local tutor...");
			const response = await this.postJson<TutorResponse>("/ask", {
				question,
				mode,
				note_path: file.path,
				selection_text: selection,
				note_text: noteText,
				attachments,
				allow_cloud_fallback: this.settings.allowCloudFallback,
			});

			const outputFile = await this.writeTutorNote(file, question, mode, response);
			await this.app.workspace.getLeaf(true).openFile(outputFile);
			new Notice(`Tutor response saved to ${outputFile.path}`);
		} catch (error) {
			new Notice(renderError(error));
		}
	}

	private async collectAttachmentPayloads(file: TFile, content: string): Promise<AttachmentPayload[]> {
		const attachmentPaths = extractAttachments(content);
		const payloads: AttachmentPayload[] = [];

		for (const rawPath of attachmentPaths) {
			const linkedFile = this.app.metadataCache.getFirstLinkpathDest(rawPath, file.path);
			if (!linkedFile) {
				continue;
			}

			const arrayBuffer = await this.app.vault.readBinary(linkedFile);
			const sizeBytes = arrayBuffer.byteLength;
			if (sizeBytes > this.settings.maxAttachmentBytes) {
				continue;
			}

			payloads.push({
				name: linkedFile.path,
				media_type: guessMediaType(linkedFile.extension),
				base64_content: toBase64(arrayBuffer),
				size_bytes: sizeBytes,
			});
		}

		return payloads;
	}

	private async writeTutorNote(
		sourceFile: TFile,
		question: string,
		mode: TutorMode,
		response: TutorResponse,
	): Promise<TFile> {
		await ensureFolder(this.app, this.settings.outputFolder);
		const safeQuestion = sanitizeFileName(question).slice(0, 48) || "tutor-response";
		const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
		const path = normalizePath(`${this.settings.outputFolder}/${timestamp}-${safeQuestion}.md`);
		const content = renderTutorNote(sourceFile, question, mode, response);
		return await this.app.vault.create(path, content);
	}

	private async promptForQuestion(mode: TutorMode, fileName: string): Promise<string | null> {
		const placeholderByMode: Record<TutorMode, string> = {
			tutor: `What do you want to understand about ${fileName}?`,
			quiz: `What should the quiz focus on in ${fileName}?`,
			"study-plan": `What should the study plan cover in ${fileName}?`,
		};
		return new Promise((resolve) => {
			const modal = new QuestionModal(this.app, placeholderByMode[mode], resolve);
			modal.open();
		});
	}

	private async postJson<T>(route: string, payload: unknown): Promise<T> {
		const response = await requestUrl({
			url: `${this.settings.serviceUrl}${route}`,
			method: "POST",
			contentType: "application/json",
			body: JSON.stringify(payload),
		});

		if (response.status >= 400) {
			const message = extractErrorMessage(response.text);
			throw new Error(message);
		}

		return response.json as T;
	}
}

class QuestionModal extends Modal {
	private readonly placeholder: string;
	private readonly onSubmit: (value: string | null) => void;
	private inputEl!: HTMLInputElement;

	constructor(app: App, placeholder: string, onSubmit: (value: string | null) => void) {
		super(app);
		this.placeholder = placeholder;
		this.onSubmit = onSubmit;
	}

	onOpen(): void {
		const { contentEl } = this;
		contentEl.createEl("h2", { text: "Tutor Prompt" });
		this.inputEl = contentEl.createEl("input", {
			type: "text",
			attr: { placeholder: this.placeholder },
		});
		this.inputEl.style.width = "100%";
		this.inputEl.focus();
		this.inputEl.addEventListener("keydown", (event) => {
			if (event.key === "Enter") {
				event.preventDefault();
				this.submit();
			}
		});

		const actions = contentEl.createDiv({ cls: "offline-tutor-actions" });
		const submitButton = actions.createEl("button", { text: "Send" });
		submitButton.addEventListener("click", () => this.submit());
		const cancelButton = actions.createEl("button", { text: "Cancel" });
		cancelButton.addEventListener("click", () => {
			this.onSubmit(null);
			this.close();
		});
	}

	onClose(): void {
		this.contentEl.empty();
	}

	private submit(): void {
		const value = this.inputEl.value.trim();
		this.onSubmit(value || null);
		this.close();
	}
}

class OfflineTutorSettingTab extends PluginSettingTab {
	plugin: OfflineTutorPlugin;

	constructor(app: App, plugin: OfflineTutorPlugin) {
		super(app, plugin);
		this.plugin = plugin;
	}

	display(): void {
		const { containerEl } = this;
		containerEl.empty();

		new Setting(containerEl)
			.setName("Tutor service URL")
			.setDesc("Local service endpoint used by desktop and mobile.")
			.addText((text) =>
				text
					.setPlaceholder("http://127.0.0.1:8123")
					.setValue(this.plugin.settings.serviceUrl)
					.onChange(async (value) => {
						this.plugin.settings.serviceUrl = value.trim();
						await this.plugin.saveSettings();
					}),
			);

		new Setting(containerEl)
			.setName("Output folder")
			.setDesc("Folder inside the vault where tutor responses are saved.")
			.addText((text) =>
				text.setValue(this.plugin.settings.outputFolder).onChange(async (value) => {
					this.plugin.settings.outputFolder = value.trim() || DEFAULT_SETTINGS.outputFolder;
					await this.plugin.saveSettings();
				}),
			);

		new Setting(containerEl)
			.setName("Use whole note when there is no selection")
			.addToggle((toggle) =>
				toggle.setValue(this.plugin.settings.includeWholeNoteWhenNoSelection).onChange(async (value) => {
					this.plugin.settings.includeWholeNoteWhenNoSelection = value;
					await this.plugin.saveSettings();
				}),
			);

		new Setting(containerEl)
			.setName("Allow cloud fallback")
			.setDesc("Only used if the tutor service is configured to allow it.")
			.addToggle((toggle) =>
				toggle.setValue(this.plugin.settings.allowCloudFallback).onChange(async (value) => {
					this.plugin.settings.allowCloudFallback = value;
					await this.plugin.saveSettings();
				}),
			);

		new Setting(containerEl)
			.setName("Max attachment bytes")
			.setDesc("Attachments larger than this are skipped when asking multimodal questions.")
			.addText((text) =>
				text.setValue(String(this.plugin.settings.maxAttachmentBytes)).onChange(async (value) => {
					const parsed = Number.parseInt(value, 10);
					this.plugin.settings.maxAttachmentBytes = Number.isFinite(parsed)
						? parsed
						: DEFAULT_SETTINGS.maxAttachmentBytes;
					await this.plugin.saveSettings();
				}),
			);
	}
}

function renderTutorNote(
	sourceFile: TFile,
	question: string,
	mode: TutorMode,
	response: TutorResponse,
): string {
	const sourceLines =
		response.sources.map((source) => `- [[${source.path}]] (${source.score})`).join("\n") || "- None";
	const followUps =
		response.follow_up_questions.map((questionText) => `- ${questionText}`).join("\n") || "- None";
	const practice =
		response.practice_tasks.map((task) => `- ${task}`).join("\n") || "- None";
	const flags = response.safety_flags.map((flag) => `- ${flag}`).join("\n") || "- None";

	return [
		"---",
		`source_note: ${sourceFile.path}`,
		`mode: ${mode}`,
		`provider: ${response.provider}`,
		`fallback_used: ${response.fallback_used}`,
		`created_at: ${new Date().toISOString()}`,
		"---",
		"",
		`# Tutor Response: ${sourceFile.basename}`,
		"",
		"## Question",
		"",
		question,
		"",
		"## Summary",
		"",
		response.summary,
		"",
		response.answer_markdown,
		"",
		"## Follow-Up Questions",
		"",
		followUps,
		"",
		"## Practice Tasks",
		"",
		practice,
		"",
		"## Sources",
		"",
		sourceLines,
		"",
		"## Safety Flags",
		"",
		flags,
		"",
	].join("\n");
}

function parseFrontmatter(content: string): Record<string, unknown> {
	if (!content.startsWith("---\n")) {
		return {};
	}

	const markerIndex = content.indexOf("\n---\n", 4);
	if (markerIndex === -1) {
		return {};
	}

	const frontmatterText = content.slice(4, markerIndex);
	const frontmatter: Record<string, unknown> = {};
	let currentKey: string | null = null;

	for (const line of frontmatterText.split("\n")) {
		if (!line.trim()) {
			continue;
		}
		if ((line.startsWith("  - ") || line.startsWith("- ")) && currentKey) {
			const listValue = Array.isArray(frontmatter[currentKey]) ? (frontmatter[currentKey] as string[]) : [];
			listValue.push(line.split("- ", 2)[1].trim());
			frontmatter[currentKey] = listValue;
			continue;
		}
		const separatorIndex = line.indexOf(":");
		if (separatorIndex === -1) {
			continue;
		}
		const key = line.slice(0, separatorIndex).trim();
		const value = line.slice(separatorIndex + 1).trim();
		if (value) {
			frontmatter[key] = value;
			currentKey = null;
		} else {
			frontmatter[key] = [];
			currentKey = key;
		}
	}

	return frontmatter;
}

function extractLinks(content: string): string[] {
	const links = new Set<string>();
	for (const match of content.matchAll(WIKILINK_PATTERN)) {
		const link = match[1]?.trim();
		if (link) {
			links.add(link);
		}
	}
	return Array.from(links);
}

function extractAttachments(content: string): string[] {
	const attachments = new Set<string>();
	for (const match of content.matchAll(EMBED_PATTERN)) {
		const path = match[1]?.trim();
		if (path) {
			attachments.add(path);
		}
	}
	for (const match of content.matchAll(MARKDOWN_MEDIA_PATTERN)) {
		const path = match[1]?.trim();
		if (path) {
			attachments.add(path);
		}
	}
	return Array.from(attachments);
}

function extractTags(content: string, frontmatter: Record<string, unknown>): string[] {
	const tags = new Set<string>();
	const frontmatterTags = frontmatter.tags;
	if (typeof frontmatterTags === "string" && frontmatterTags.trim()) {
		tags.add(frontmatterTags.trim());
	}
	if (Array.isArray(frontmatterTags)) {
		for (const tag of frontmatterTags) {
			if (typeof tag === "string" && tag.trim()) {
				tags.add(tag.trim());
			}
		}
	}
	for (const match of content.matchAll(INLINE_TAG_PATTERN)) {
		const tag = match[2]?.trim();
		if (tag) {
			tags.add(tag);
		}
	}
	return Array.from(tags);
}

function asString(value: unknown): string | undefined {
	return typeof value === "string" && value.trim() ? value.trim() : undefined;
}

async function ensureFolder(app: App, path: string): Promise<void> {
	const normalized = normalizePath(path);
	if (await app.vault.adapter.exists(normalized)) {
		return;
	}
	const segments = normalized.split("/");
	for (let index = 1; index <= segments.length; index += 1) {
		const candidate = segments.slice(0, index).join("/");
		if (!(await app.vault.adapter.exists(candidate))) {
			await app.vault.createFolder(candidate);
		}
	}
}

function sanitizeFileName(input: string): string {
	return input.replace(/[\\/:*?"<>|]/g, "").replace(/\s+/g, "-").toLowerCase();
}

function guessMediaType(extension: string): string {
	const normalized = extension.toLowerCase();
	if (["png", "jpg", "jpeg", "gif", "webp"].includes(normalized)) {
		return `image/${normalized === "jpg" ? "jpeg" : normalized}`;
	}
	if (["mp3", "wav", "m4a", "ogg"].includes(normalized)) {
		return `audio/${normalized}`;
	}
	if (["mp4", "mov", "webm"].includes(normalized)) {
		return `video/${normalized}`;
	}
	if (normalized === "pdf") {
		return "application/pdf";
	}
	return "application/octet-stream";
}

function toBase64(buffer: ArrayBuffer): string {
	let binary = "";
	const bytes = new Uint8Array(buffer);
	const chunkSize = 0x8000;
	for (let index = 0; index < bytes.length; index += chunkSize) {
		const chunk = bytes.subarray(index, index + chunkSize);
		binary += String.fromCharCode(...chunk);
	}
	return btoa(binary);
}

function extractErrorMessage(text: string): string {
	try {
		const parsed = JSON.parse(text) as { detail?: string };
		return parsed.detail ?? text;
	} catch {
		return text;
	}
}

function renderError(error: unknown): string {
	if (error instanceof Error) {
		return `Offline Tutor: ${error.message}`;
	}
	return "Offline Tutor: unexpected error";
}

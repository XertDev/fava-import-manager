export interface ReviewFile {
    accepted: boolean;
    failed: boolean;
    failure_reason: string | null;
    identified: boolean;
    name: string;
    skipped: boolean;
}

export interface ReviewPosting {
    account: string;
    amount: string | null;
}

export interface ReviewEntry {
    date: string;
    payee: string;
    narration: string;
    postings: ReviewPosting[];
}

export interface ReviewResult {
    entries: ReviewEntry[];
    file: ReviewFile;
}
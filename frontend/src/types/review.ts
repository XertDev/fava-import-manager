export interface ReviewFile {
    accepted: boolean;
    failed: boolean;
    failure_reason: string | null;
    identified: boolean;
    name: string;
    skipped: boolean;
}

export interface Posting {
    meta: Metadata | null;
    account: string;
    amount: string | null;
}

export type MetadataValue = string | number | boolean;

export interface Metadata {
    meta: Record<string, MetadataValue>
}

export interface Transaction {
    meta: Metadata;
    date: string;
    flag: string | null;
    payee: string | null;
    narration: string | null;
    tags: string[];
    links: string[];
    postings: Posting[];
}

export interface ReviewResult {
    entries: Transaction[];
    file_index: number;
    file: ReviewFile;
}
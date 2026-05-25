export type MetadataValue = unknown;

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

export interface Posting {
    meta: Metadata | null;
    account: string;
    amount: string | null;
}

import type {Transaction} from "./transaction";

export interface ReviewFile {
    accepted: boolean;
    failed: boolean;
    failure_reason: string | null;
    identified: boolean;
    name: string;
    skipped: boolean;
}

export interface ReviewTransaction extends Transaction {
    duplicate: boolean;
}

export interface ReviewData {
    entries: ReviewTransaction[];
    file_index: number;
    total_files: number;
    file: ReviewFile;
}

export interface ReviewInput {
    entries: Transaction[];
    file_index: number;
    total_files: number;
    file: ReviewFile;
}
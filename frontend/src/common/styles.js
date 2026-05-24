import { css } from "@emotion/css";

export const fimContainer = css`
    margin: 0 auto;
`;

export const fimButton = css`
    margin-right: 0.5rem;
    padding: 0.4rem 0.8rem;
    
    
    &.primary {
        background: var(--link-color);
        color: white;
        border: none;
    }
    
    &:disabled {
        background: var(--disabled-color);
        border: 1px solid var(--border-lighter);
    }
`

export const fimStateCard = css`
    padding: 2rem;
    text-align: center;
`
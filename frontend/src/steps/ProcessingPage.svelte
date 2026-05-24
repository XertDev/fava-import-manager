<script>
</script>

<div class="fim-progress">
    <div class="fim-progress-bar"></div>
</div>

<style>
    .fim-progress {
        position: relative;
        height: 4px;
        background: var(--border-lighter);
        overflow: hidden;
    }

    .fim-progress-bar {
        position: absolute;
        top: 0;
        left: 0;

        width: 30%;
        height: 100%;
        background: var(--link-color);

        animation: loading 1.2s infinite ease-in-out;
    }

    @keyframes loading {
        from {
            transform: translateX(-100%);
        }

        to {
            transform: translateX(400%);
        }
    }
</style>
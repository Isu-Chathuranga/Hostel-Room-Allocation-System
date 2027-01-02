import { useEffect, useRef } from "react";

export default function RecordForm({
    children,
    onSubmit,
    busy = false,
    errors = {},
    className = "",
}) {
    const formRef = useRef(null);

    useEffect(() => {
        if (!errors || Object.keys(errors).length === 0) return;

        const firstError = Object.keys(errors)[0];
        const control = formRef.current?.elements.namedItem(firstError);

        control?.focus();
    }, [errors]);

    function handleSubmit(event) {
        event.preventDefault();
        onSubmit?.(event);
    }

    return (
        <form
            ref={formRef}
            onSubmit={handleSubmit}
            className={`record-form ${className}`.trim()}
            aria-busy={busy}
            noValidate
        >
            <fieldset disabled={busy} className="record-form-fields">
                {children}
            </fieldset>
        </form>
    );
}
// Copyright 2026 Google LLC
// Licensed under the Apache License, Version 2.0 (the "License");
import { getErrorMessage } from "@/lib/utils";
import { useRouteError } from "react-router-dom";
export default function Error() {
  const error = useRouteError();
  return (
    <main id="error-page">
      <h3>Oops!</h3>
      <p>Sorry, an unexpected error has occurred.</p>
      <code>
        <i>{getErrorMessage(error)}</i>
      </code>
      <footer>Industrial AI Demo</footer>
    </main>
  );
}

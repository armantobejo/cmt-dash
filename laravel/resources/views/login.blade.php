<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login — CMT Dashboard</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css">
</head>
<body class="d-flex align-items-center justify-content-center min-vh-100">
    <div class="card" style="max-width: 400px; width: 100%;">
        <div class="card-body p-4">
            <div class="d-flex align-items-center mb-3">
                <i class="bi bi-box-seam fs-3 me-2 text-primary"></i>
                <div>
                    <h4 class="mb-0">Login</h4>
                    <small class="text-body-secondary">CMT Dashboard</small>
                </div>
            </div>
            @if (isset($error))
                <div class="alert alert-danger py-2 small">{{ $error }}</div>
            @endif
            <form method="post" action="/login">
                @csrf
                <div class="mb-3">
                    <label class="form-label small">Username</label>
                    <input class="form-control" name="username" autofocus required>
                </div>
                <div class="mb-3">
                    <label class="form-label small">Password</label>
                    <input class="form-control" name="password" type="password" required>
                </div>
                <button class="btn btn-primary w-100" type="submit">Sign In</button>
            </form>
            <p class="text-body-secondary small mt-3 mb-0">Contact admin if you don&#39;t have an account.</p>
        </div>
    </div>
</body>
</html>

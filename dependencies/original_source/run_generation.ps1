param([ValidateSet('dev','test')][string]$Split='dev',[string]$Python='python')
$ErrorActionPreference='Stop'
$PreviousB2ProcessKey=$env:DASHSCOPE_API_KEY
try {
    if ([string]::IsNullOrWhiteSpace($env:DASHSCOPE_API_KEY)) {
        $env:DASHSCOPE_API_KEY=[Environment]::GetEnvironmentVariable('DASHSCOPE_API_KEY','Machine')
    }
    if ([string]::IsNullOrWhiteSpace($env:DASHSCOPE_API_KEY)) {
        $env:DASHSCOPE_API_KEY=[Environment]::GetEnvironmentVariable('DASHSCOPE_API_KEY','User')
    }
    if ([string]::IsNullOrWhiteSpace($env:DASHSCOPE_API_KEY)) { throw 'DASHSCOPE_API_KEY is not configured' }
    & $Python (Join-Path $PSScriptRoot 'experiment.py') --split $Split --workers 4 --interval 0.75
    $B2GenerationExitCode=$LASTEXITCODE
} finally {
    $env:DASHSCOPE_API_KEY=$PreviousB2ProcessKey
    $PreviousB2ProcessKey=$null
}
exit $B2GenerationExitCode

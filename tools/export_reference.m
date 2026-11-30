function export_reference()
%EXPORT_REFERENCE Save MATLAB reference results for the Python port.
%   Writes tests/reference/matlab_reference.json with deterministic
%   profiles, random profiles together with the uniform numbers that
%   generate their phases, one composed road and the ISO 8608 PSD.

root = fileparts(fileparts(mfilename('fullpath')));
addpath(fullfile(root, 'src'));
outDir = fullfile(root, 'tests', 'reference');
if ~isfolder(outDir)
    mkdir(outDir);
end

reference = struct();
reference.matlab_release = version('-release');

% ISO 8608 target PSD
n = [0.011; 0.05; 0.1; 0.5; 1; 2.83];
classes = {'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'};
psd = cell(1, numel(classes));
for k = 1:numel(classes)
    psd{k} = struct('road_class', classes{k}, 'n', n, ...
        'G', roadprofile.iso8608PSD(classes{k}, n));
end
reference.psd = psd;

% Deterministic profiles: function name and argument list
L = 20;
dx = 0.05;
calls = {
    'sine',      {L, dx, 0.5, 0.01, 'Phase', 0.3}
    'washboard', {L, dx, 0.01, 0.6}
    'chirp',     {L, dx, 0.1, 2, 0.01}
    'multiSine', {L, dx, [0.2 1], [0.01 0.002], 'Phase', [0 1]}
    'bump',      {L, dx, 0.05, 2, 5}
    'pothole',   {L, dx, 0.05, 2, 5}
    'crest',     {L, dx, 0.05, 3, 5}
    'valley',    {L, dx, 0.05, 3, 5}
    'edge',      {L, dx, 0.03, 5, 10}
    'step',      {L, dx, 0.05, 10}
    'step',      {L, dx, 0.05, 10, 'Width', 1}
    'kink',      {L, dx, 10, 0.01, -0.02}
    'flat',      {L, dx, 0.1}
    };
deterministic = cell(1, size(calls, 1));
for k = 1:size(calls, 1)
    args = calls{k, 2};
    p = feval("roadprofile." + calls{k, 1}, args{:});
    deterministic{k} = struct('pattern', calls{k, 1}, ...
        'args', {args}, 'z', p.z);
end
reference.deterministic = deterministic;

% ISO 8608 random profiles: L, dx, class, seed, NMin, NMax
isoCalls = {
    100,    0.05, 'B', 1,  0.011, 2.83
    100.05, 0.05, 'C', 7,  0.011, 2.83   % odd number of samples
    50,     0.05, 'E', 42, 0.011, Inf    % up to Nyquist
    };
iso = cell(1, size(isoCalls, 1));
for k = 1:size(isoCalls, 1)
    [Lr, dxr, cls, seed, nMin, nMax] = isoCalls{k, :};
    p = roadprofile.iso8608Profile(Lr, dxr, cls, ...
        Seed=seed, NMin=nMin, NMax=nMax);
    [N, lines] = spectralLines(Lr, dxr);
    dn = 1 / (N * dxr);
    f = lines * dn;   % same arithmetic as iso8608Profile
    inBand = f >= nMin & f <= nMax;
    lines = lines(inBand);
    f = f(inBand);
    G = roadprofile.iso8608PSD(cls, f);
    u = uniforms(seed, numel(lines));

    % Independent check: direct cosine sum instead of the IFFT
    amp = sqrt(G / (N * dxr) / 2);
    zSum = 2 * cos(2*pi * (0:N-1)' * lines' / N + 2*pi*u') * amp;
    assert(max(abs(zSum - p.z)) < 1e-9, 'Phase reconstruction failed');
    assert(abs(mean(p.z.^2) - sum(G) / (N * dxr)) < 1e-12 + 1e-9*mean(p.z.^2), ...
        'Variance does not match the PSD');

    c = struct('L', Lr, 'dx', dxr, 'road_class', cls, 'seed', seed, ...
        'n_min', nMin, 'n_max', nMax, 'lines', lines, 'n', f, 'G', G, ...
        'u', u, 'rms', sqrt(mean(p.z.^2)), 'z', p.z);
    if isinf(nMax)
        c.n_max = 'Inf';
    end
    iso{k} = c;
end
reference.iso8608 = iso;

% Narrow-band random profiles
nbCalls = {
    'cobblestone',  20, 0.05, 0.005, 0.5, 3
    'belgianBlock', 20, 0.05, 0.008, 0.3, 5
    };
narrow = cell(1, size(nbCalls, 1));
for k = 1:size(nbCalls, 1)
    [name, Lr, dxr, h, wl, seed] = nbCalls{k, :};
    p = feval("roadprofile." + name, Lr, dxr, h, wl, "Seed", seed);
    [~, lines] = spectralLines(Lr, dxr);
    r = sqrt(mean(p.z.^2));
    assert(abs(r - h) < 1e-9, 'RMS does not match the requested value');
    narrow{k} = struct('pattern', name, 'L', Lr, 'dx', dxr, ...
        'rms_height', h, 'wavelength', wl, 'seed', seed, ...
        'u', uniforms(seed, numel(lines)), 'rms', r, 'z', p.z);
end
reference.narrow_band = narrow;

% Composed road, with an overlap between the first two segments
Lc = 60;
segments = [ ...
    struct('Start', 0,  'Stop', 30, 'Type', 'iso8608',     'Params', {{'C'}}), ...
    struct('Start', 0,  'Stop', 10, 'Type', 'sine',        'Params', {{0.5, 0.01}}), ...
    struct('Start', 30, 'Stop', 45, 'Type', 'cobblestone', 'Params', {{0.005, 0.5}}), ...
    struct('Start', 45, 'Stop', 55, 'Type', 'bump',        'Params', {{0.05, 2, 3}})];
p = roadprofile.compose(Lc, dx, segments, Seed=42);
random = {};
for k = 1:numel(p.segments)
    seg = p.segments(k);
    if isempty(seg.SeedUsed)
        continue
    end
    Ls = (round(seg.Stop / dx) - round(seg.Start / dx)) * dx;
    [N, lines] = spectralLines(Ls, dx);
    if strcmp(seg.Type, 'iso8608')
        f = lines * (1 / (N * dx));
        lines = lines(f >= 0.011 & f <= 2.83);
    end
    random{end+1} = struct('segment_index', k - 1, 'seed', seg.SeedUsed, ...
        'u', uniforms(seg.SeedUsed, numel(lines))); %#ok<AGROW>
end
reference.compose = struct('L', Lc, 'dx', dx, 'segments', p.segments, ...
    'random_segments', {random}, 'z', p.z);

outFile = fullfile(outDir, 'matlab_reference.json');
writelines(jsonencode(reference, 'PrettyPrint', true), outFile);
fprintf('Deterministic: %d, ISO: %d, narrow-band: %d, random segments: %d\n', ...
    numel(deterministic), numel(iso), numel(narrow), numel(random));
fprintf('Written: %s\n', outFile);
end

function [N, lines] = spectralLines(L, dx)
%spectralLines Sample count and spectral line indices (no DC, no Nyquist).
N = round(L / dx);
lines = (1:ceil(N/2)-1)';
end

function u = uniforms(seed, M)
%uniforms Same random numbers drawn inside roadprofile for a given seed.
previousState = rng;
rng(seed, 'twister');
u = rand(M, 1);
rng(previousState);
end

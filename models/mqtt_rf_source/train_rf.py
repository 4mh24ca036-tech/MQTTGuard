"""Train the unbalanced MQTTset RF baseline; never modify source files."""
import argparse
import gc
import hashlib
import importlib.metadata
import json
import logging
import os
import platform
import shutil
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.utils import shuffle

from preprocessing import (
    CLASSES, FEATURES, SEED, SOURCES, FrozenCategoryEncoder, global_categories,
)

PAPER = {
    'accuracy': 0.9942991408704308,
    'weighted_f1': 0.9943007213915611,
    'training_seconds': 1375.6648,
    'inference_seconds': 35.8725,
}
PAPER_SUPPORT = dict(zip(CLASSES, [4351, 39077, 184, 3574715, 3278, 2761]))


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding='utf-8')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def find_root(arg):
    if arg:
        return Path(arg).resolve()
    for path in [Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent, Path.cwd()]:
        if (path / 'Data' / 'CSV' / 'legitimate_1w.csv').is_file():
            return path.resolve()
    raise FileNotFoundError('Cannot find archive. Pass --data-root "D:\\download\\archive".')


def make_plots(out, matrix, report, metrics):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    plt.rcParams.update({'font.size': 10, 'figure.dpi': 130})
    for normalized in [False, True]:
        data = matrix / matrix.sum(axis=1, keepdims=True) if normalized else matrix
        fig, ax = plt.subplots(figsize=(9, 7))
        image = ax.imshow(data, cmap='Blues', vmin=0, vmax=1 if normalized else None)
        fig.colorbar(image, ax=ax, label='Recall fraction' if normalized else 'Records')
        ax.set(xticks=range(6), yticks=range(6), xticklabels=CLASSES, yticklabels=CLASSES,
               xlabel='Predicted class', ylabel='Actual class',
               title='Random Forest confusion matrix' + (' — row normalized' if normalized else ' — counts'))
        plt.setp(ax.get_xticklabels(), rotation=35, ha='right')
        threshold = float(data.max()) / 2
        for i in range(6):
            for j in range(6):
                text = f'{data[i,j]:.1%}' if normalized else f'{int(data[i,j]):,}'
                ax.text(j, i, text, ha='center', va='center', fontsize=9,
                        color='white' if data[i,j] > threshold else '#172536')
        fig.tight_layout()
        fig.savefig(out / ('confusion_matrix_normalized.png' if normalized else 'confusion_matrix_counts.png'))
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(6)
    for offset, key, color in [(-.25, 'precision', '#277da1'), (0, 'recall', '#43aa8b'), (.25, 'f1-score', '#f8961e')]:
        ax.bar(x + offset, [report[c][key] for c in CLASSES], width=.25, label=key, color=color)
    ax.set(xticks=x, xticklabels=CLASSES, ylim=(0, 1.05), ylabel='Score', title='Held-out performance by class')
    ax.legend(loc='lower right'); ax.grid(axis='y', alpha=.2); ax.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(out / 'class_metrics.png'); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    x = np.arange(2)
    bars1 = ax.bar(x - .18, [PAPER['accuracy'], PAPER['weighted_f1']], width=.36, label='Paper', color='#6c8ea4')
    bars2 = ax.bar(x + .18, [metrics['accuracy'], metrics['weighted_f1']], width=.36, label='This run', color='#16697a')
    ax.bar_label(bars1, fmt='%.6f', padding=3); ax.bar_label(bars2, fmt='%.6f', padding=3)
    ax.set(xticks=x, xticklabels=['Accuracy', 'Weighted F1'], ylim=(0, 1.13), title='Published RF versus this replication', ylabel='Score')
    ax.legend(loc='lower right'); fig.tight_layout(); fig.savefig(out / 'paper_comparison.png'); plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', help='Archive containing Data/CSV. Auto-detected if omitted.')
    parser.add_argument('--output-root', help='Defaults to ARCHIVE/rf_baseline_seed7. A unique run folder is created.')
    parser.add_argument('--check-only', action='store_true', help='Validate installation, input headers and configuration; do not train or create results.')
    args = parser.parse_args()
    root = find_root(args.data_root)
    paths = [(root / filename, label) for filename, label in SOURCES]
    for path, _ in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        header = pd.read_csv(path, nrows=0).columns.tolist()
        if len(header) != 60 or not set(FEATURES).issubset(header):
            raise ValueError(f'Unexpected raw CSV schema: {path}')
    model = RandomForestClassifier(random_state=SEED)
    versions = {p: importlib.metadata.version(p) for p in ['numpy', 'pandas', 'scikit-learn', 'joblib', 'matplotlib']}
    if args.check_only:
        print(json.dumps({'status': 'input headers and environment validated; no training', 'data_root': str(root),
                          'versions': versions, 'rf_parameters': model.get_params()}, indent=2))
        return

    result_root = Path(args.output_root).resolve() if args.output_root else root / 'rf_baseline_seed7'
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    out = result_root / stamp
    out.mkdir(parents=True, exist_ok=False)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s',
                        handlers=[logging.StreamHandler(), logging.FileHandler(out / 'run.log', encoding='utf-8')])
    save_json(out / 'status.json', {'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat()})
    try:
        logging.info('Output: %s', out)
        logging.info('Full raw dataset; seed 7 mix; 70/30 split; no balancing, scaling or feature selection.')
        logging.info('Default RF parameters: %s', model.get_params())
        preprocessing_start = time.perf_counter()
        frames, y_pieces, manifest = [], [], []
        offset = 0
        for path, label in paths:
            logging.info('Loading %s', path.name)
            before = path.stat()
            # Read retained columns only. All omitted fields are precisely the
            # fields removed by the original cleaner. low_memory=False makes
            # type inference deterministic across a whole source column.
            frame = pd.read_csv(path, usecols=FEATURES, low_memory=False)[FEATURES]
            frame = frame.fillna(0)
            source_dtypes = {c: str(frame[c].dtype) for c in FEATURES}
            if frame.isna().any().any():
                raise ValueError(f'Missing values remain in {path.name}')
            # Lossless storage compression. This does not select features or
            # rebalance rows. Global category codes are assigned below.
            for name in FEATURES:
                frame[name] = frame[name].astype('category')
            frames.append(frame)
            y_pieces.append(np.full(len(frame), CLASSES.index(label), dtype=np.int8))
            manifest.append({'file': str(path), 'label': label, 'rows': len(frame),
                             'source_row_offset': offset, 'bytes': before.st_size,
                             'mtime_ns': before.st_mtime_ns, 'sha256': sha256(path),
                             'dtypes_before_category_encoding': source_dtypes})
            offset += len(frame)
            logging.info('%s: %s records', label, f'{len(frame):,}')
            del frame; gc.collect()

        categories = global_categories(frames)
        encoder = FrozenCategoryEncoder(categories)
        # Persist all-row feature codes on disk to reduce peak RAM. RF itself
        # still needs enough RAM for the full training subset and its trees.
        scratch = out / 'encoded_features.tmp'
        X = np.memmap(scratch, mode='w+', dtype=np.float32, shape=(offset, len(FEATURES)))
        start = 0
        sample_X = frames[0].iloc[:100].copy()
        for index, frame in enumerate(frames):
            for j, name in enumerate(FEATURES):
                codes = frame[name].cat.set_categories(categories[name]).cat.codes
                if (codes < 0).any():
                    raise ValueError('Category vocabulary failed to preserve values.')
                X[start:start + len(frame), j] = codes.to_numpy(dtype=np.float32)
            start += len(frame)
            frames[index] = None
            del frame; gc.collect()
        X.flush()
        y = np.concatenate(y_pieces); del y_pieces, frames
        # Equivalent row ordering to shuffle(concat, random_state=7), followed
        # by the supplied commented train_test_split(... random_state=7).
        mixed = shuffle(np.arange(len(y), dtype=np.int64), random_state=SEED)
        train_index, test_index = train_test_split(mixed, test_size=.30, random_state=SEED,
                                                  shuffle=True, stratify=None)
        del mixed
        np.savez_compressed(out / 'split_indices.npz', train=train_index, test=test_index)
        y_train, y_test = y[train_index], y[test_index]
        supports = {c: {'all': int((y == i).sum()), 'train': int((y_train == i).sum()),
                        'test': int((y_test == i).sum())} for i, c in enumerate(CLASSES)}
        save_json(out / 'dataset_manifest.json', manifest)
        save_json(out / 'class_supports.json', supports)
        save_json(out / 'features.json', FEATURES)
        save_json(out / 'label_mapping.json', {c: i for i, c in enumerate(CLASSES)})
        joblib.dump({'categories': categories, 'features': FEATURES, 'classes': CLASSES,
                     'seed': SEED, 'missing_fill_value': 0}, out / 'preprocessing.joblib')
        config = {'seed': SEED, 'mix_seed': SEED, 'split_seed': SEED, 'test_size': .30,
                  'shuffle': True, 'stratify': None, 'feature_count': len(FEATURES),
                  'n_all': len(y), 'n_train': len(train_index), 'n_test': len(test_index),
                  'source_concat_order': SOURCES, 'csv_low_memory': False,
                  'category_vocabulary_scope': 'all raw records before splitting, matching supplied commented one-dataset code',
                  'rf_parameters': model.get_params(), 'versions': versions,
                  'python': sys.version, 'platform': platform.platform(), 'processor': platform.processor(),
                  'paper_targets': PAPER,
                  'paper_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7698741/',
                  'caveats': ['Historical dependency versions are unpinned; this is a modern-default replication.',
                              'Raw files contain 130223 DoS rows; the released original train/test pair contains 130233.',
                              'Fresh seed-7 mixing and splitting is not the released train70/test30 partition.',
                              'Global category vocabulary is retained for replication; it sees test feature values but not test labels.',
                              'No deduplication or group-separated split is introduced.']}
        config['preprocessing_seconds'] = time.perf_counter() - preprocessing_start
        save_json(out / 'run_config.json', config)

        logging.info('Materializing training matrix: %s x 33', f'{len(train_index):,}')
        X_train = X[train_index]
        gc.collect()
        logging.info('Training RandomForestClassifier(random_state=7). This can take a long time.')
        start = time.perf_counter(); model.fit(X_train, y_train); training_seconds = time.perf_counter() - start
        del X_train; gc.collect()
        logging.info('Training complete in %.3f s; preparing test matrix.', training_seconds)
        X_test = X[test_index]
        start = time.perf_counter(); predicted = model.predict(X_test); inference_seconds = time.perf_counter() - start
        del X_test; gc.collect()
        matrix = confusion_matrix(y_test, predicted, labels=range(6))
        report = classification_report(y_test, predicted, labels=range(6), target_names=CLASSES,
                                       output_dict=True, zero_division=0)
        metrics = {'accuracy': accuracy_score(y_test, predicted),
                   'weighted_f1': f1_score(y_test, predicted, average='weighted'),
                   'macro_f1': f1_score(y_test, predicted, average='macro'),
                   'balanced_accuracy': balanced_accuracy_score(y_test, predicted),
                   'training_seconds': training_seconds, 'inference_seconds': inference_seconds,
                   'majority_class_accuracy': int((y_test == CLASSES.index('legitimate')).sum()) / len(y_test)}
        metrics['difference_from_paper'] = {k: metrics[k] - v for k, v in PAPER.items()}
        metrics['test_support_difference_from_paper'] = {c: supports[c]['test'] - PAPER_SUPPORT[c] for c in CLASSES}
        save_json(out / 'metrics.json', metrics)
        save_json(out / 'classification_report.json', report)
        pd.DataFrame(report).transpose().to_csv(out / 'classification_report.csv', index_label='class_or_average')
        pd.DataFrame(matrix, index=CLASSES, columns=CLASSES).to_csv(out / 'confusion_matrix.csv', index_label='actual_class')
        np.savez_compressed(out / 'test_predictions.npz', raw_row_index=test_index, y_true=y_test, y_pred=predicted)

        logging.info('Saving frozen RF and complete prediction pipeline.')
        joblib.dump(model, out / 'random_forest.joblib', compress=3)
        pipeline = Pipeline([('preprocess', encoder), ('rf', model)])
        joblib.dump(pipeline, out / 'frozen_pipeline.joblib', compress=3)
        # A saved-model check verifies the encoder and serialization together.
        expected = model.predict(encoder.transform(sample_X))
        del pipeline, model; gc.collect()
        reloaded = joblib.load(out / 'frozen_pipeline.joblib')
        np.testing.assert_array_equal(reloaded.predict(sample_X), expected)
        del reloaded
        for name in ['preprocessing.py', 'train_rf.py']:
            shutil.copy2(Path(__file__).with_name(name), out / name)
        (out / 'requirements-lock.txt').write_text('\n'.join(f'{name}=={version}' for name, version in versions.items()) + '\n', encoding='utf-8')
        make_plots(out, matrix, report, metrics)
        for entry in manifest:
            stat = Path(entry['file']).stat()
            if stat.st_size != entry['bytes'] or stat.st_mtime_ns != entry['mtime_ns']:
                raise RuntimeError(f'Source changed during run: {entry["file"]}')
        del X; gc.collect(); scratch.unlink()
        notes = ['# MQTTset Random Forest replication results', '',
                 'Seed 7 mixing and 70/30 split of the six raw CSVs; all 33 paper features; no balancing, scaling or feature selection.', '',
                 f'Train records: {len(train_index):,}; test records: {len(test_index):,}.', '',
                 '| Metric | This run | Paper | Difference |', '|---|---:|---:|---:|']
        for key, target in PAPER.items():
            notes.append(f'| {key} | {metrics[key]:.10f} | {target:.10f} | {metrics[key]-target:+.10f} |')
        notes += ['', f'Macro F1: {metrics["macro_f1"]:.6f}; balanced accuracy: {metrics["balanced_accuracy"]:.6f}.', '',
                  'Timing measures fit/predict only, excluding data preparation and disk I/O. Hardware differs from the paper.', '',
                  '## Replication limits', ''] + ['- ' + x for x in config['caveats']]
        notes += ['', '## Plots', '', '![Normalized confusion matrix](confusion_matrix_normalized.png)', '',
                  '![Class metrics](class_metrics.png)', '', '![Paper comparison](paper_comparison.png)', '',
                  'The frozen pipeline expects a DataFrame with named features and returns integer labels. Keep preprocessing.py importable when loading it. See label_mapping.json for label names.']
        (out / 'RESULTS.md').write_text('\n'.join(notes) + '\n', encoding='utf-8')
        save_json(out / 'status.json', {'status': 'complete', 'completed_utc': datetime.now(timezone.utc).isoformat(),
                                        'source_size_and_mtime_unchanged': True, 'serialization_check': 'passed'})
        logging.info('COMPLETE. Metrics: %s', metrics)
        logging.info('Results saved in %s', out)
    except BaseException:
        save_json(out / 'status.json', {'status': 'failed_or_interrupted', 'error': traceback.format_exc()})
        logging.exception('Run did not complete. Original files were not modified.')
        raise


if __name__ == '__main__':
    main()

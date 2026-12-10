# Copyright (C) 2026 Intel Corporation
# SPDX-FileCopyrightText: 2026 The Linux Foundation
# SPDX-License-Identifier: Apache-2.0

"""Fixture tests for the E2E OnRamp configuration helper (image lists and local charts)."""

import contextlib
import importlib.util
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'update-aether-files.py'
FIXTURES = Path(__file__).parent / 'fixtures'

spec = importlib.util.spec_from_file_location('update_aether_files', SCRIPT)
update_aether_files = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(update_aether_files)


class ImageListTests(unittest.TestCase):
    registry_prefix = 'ghcr.io/omec-project/'

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.chart_dir = root / 'chart'
        values_dir = self.chart_dir / 'bess-upf'
        values_dir.mkdir(parents=True)
        shutil.copy(FIXTURES / 'user-plane-values.yaml', values_dir / 'values.yaml')
        self.base_values = root / 'user-plane-base-values.yaml'
        shutil.copy(FIXTURES / 'user-plane-base-values.yaml', self.base_values)

        control_plane_dir = self.chart_dir / 'omec-5g-core'
        control_plane_dir.mkdir()
        shutil.copy(FIXTURES / 'control-plane-values.yaml', control_plane_dir / 'values.yaml')
        self.control_plane_base_values = root / 'control-plane-base-values.yaml'
        shutil.copy(FIXTURES / 'control-plane-base-values.yaml', self.control_plane_base_values)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_legacy_single_image_override_is_unchanged(self):
        overrides = update_aether_files.build_image_overrides(
            self.chart_dir,
            self.control_plane_base_values,
            {'amf': 'localhost:5000/amf:testing'},
            self.registry_prefix,
        )

        tags = overrides['omec-5g-core']['images']['tags']
        self.assertEqual(tags['amf'], 'localhost:5000/amf:testing')
        self.assertEqual(tags['nrf'], 'ghcr.io/omec-project/5gc-nrf:rel-generic')

    def test_upf_image_list_overrides_both_images(self):
        image_overrides = update_aether_files.image_list_to_overrides(['bess', 'pfcp'])
        overrides = update_aether_files.build_image_overrides(
            self.chart_dir,
            self.base_values,
            image_overrides,
            self.registry_prefix,
        )

        content = (FIXTURES / 'aether-values-template.yaml').read_text()
        rendered = update_aether_files.apply_image_overrides_to_content(content, overrides)

        self.assertIn('bess: localhost:5000/bess:testing', rendered)
        self.assertIn('pfcp: localhost:5000/pfcp:testing', rendered)
        self.assertIn('sriov: ghcr.io/omec-project/aether-cni:rel-generic', rendered)

    def test_upf_image_list_overrides_only_pfcp(self):
        image_overrides = update_aether_files.image_list_to_overrides(['pfcp'])
        overrides = update_aether_files.build_image_overrides(
            self.chart_dir,
            self.base_values,
            image_overrides,
            self.registry_prefix,
        )

        content = (FIXTURES / 'aether-values-template.yaml').read_text()
        rendered = update_aether_files.apply_image_overrides_to_content(content, overrides)

        self.assertIn('bess: ghcr.io/omec-project/upf-bess:rel-generic', rendered)
        self.assertIn('pfcp: localhost:5000/pfcp:testing', rendered)

    def test_gnbsim_image_override_is_unchanged(self):
        aether_dir = self.temp_dir.name
        vars_dir = Path(aether_dir) / 'vars'
        vars_dir.mkdir()
        vars_file = vars_dir / 'main.yml'
        shutil.copy(FIXTURES / 'gnbsim-vars-main.yaml', vars_file)

        update_aether_files.update_vars_main(
            Path(aether_dir),
            'eth0',
            '10.0.0.2',
            'localhost:5000/gnbsim:testing',
        )

        with open(vars_file) as f:
            vars_data = yaml.safe_load(f)

        self.assertEqual(
            vars_data['gnbsim']['docker']['container']['image'],
            'localhost:5000/gnbsim:testing',
        )

    def test_rejects_duplicate_image_names(self):
        with self.assertRaisesRegex(ValueError, 'duplicates'):
            update_aether_files.image_list_to_overrides(['bess', 'bess'])

    def test_rejects_empty_image_list(self):
        with self.assertRaisesRegex(ValueError, 'must not be empty'):
            update_aether_files.image_list_to_overrides([])

    def test_rejects_image_names_with_whitespace(self):
        with self.assertRaisesRegex(ValueError, 'must be non-empty strings'):
            update_aether_files.image_list_to_overrides(['   '])
        with self.assertRaisesRegex(ValueError, 'must not contain whitespace'):
            update_aether_files.image_list_to_overrides(['bess pfcp'])

    def test_rejects_gnbsim_image_with_image_list(self):
        with patch.object(
            sys,
            'argv',
            [
                str(SCRIPT),
                self.temp_dir.name,
                '--gnbsim-image',
                'localhost:5000/gnbsim:testing',
                '--image-list',
                'bess',
            ],
        ):
            with self.assertRaisesRegex(SystemExit, '2'):
                update_aether_files.main()



class LocalChartTests(unittest.TestCase):
    """Tests for deploying a local sd-core chart instead of the published one."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)

        self.aether_dir = root / 'aether-onramp'
        vars_dir = self.aether_dir / 'vars'
        vars_dir.mkdir(parents=True)
        self.vars_file = vars_dir / 'main.yml'
        shutil.copy(FIXTURES / 'gnbsim-vars-main.yaml', self.vars_file)

        values_dir = self.aether_dir / 'deps' / '5gc' / 'roles' / 'core' / 'templates'
        values_dir.mkdir(parents=True)
        self.values_file = values_dir / 'sdcore-5g-values.yaml'
        shutil.copy(FIXTURES / 'aether-values-template.yaml', self.values_file)

        self.chart_dir = root / 'charts' / 'sdcore-helm-charts'
        self.chart_dir.mkdir(parents=True)
        (self.chart_dir / 'Chart.yaml').write_text('apiVersion: v2\nname: sd-core\nversion: 0.0.0\n')

    def tearDown(self):
        self.temp_dir.cleanup()

    def load_vars(self):
        with open(self.vars_file) as f:
            return yaml.safe_load(f)

    def run_main(self, *args):
        """Run the CLI with network detection and image configuration stubbed out."""
        stderr = io.StringIO()
        with patch.object(sys, 'argv', [str(SCRIPT), str(self.aether_dir), *args]), \
                patch.object(update_aether_files, 'get_network_info', return_value=('eth0', '10.0.0.2')) as network, \
                patch.object(update_aether_files, 'configure_sdcore_images') as configure, \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(stderr):
            update_aether_files.main()
        return network, configure, stderr

    def assertCliError(self, args, message):
        """Assert that the CLI exits with a usage error before touching any file."""
        vars_before = self.vars_file.read_text()
        values_before = self.values_file.read_text()
        with self.assertRaises(SystemExit) as raised:
            stderr_buffer = io.StringIO()
            with patch.object(sys, 'argv', [str(SCRIPT), str(self.aether_dir), *args]), \
                    patch.object(update_aether_files, 'get_network_info') as network, \
                    patch.object(update_aether_files, 'configure_sdcore_images') as configure, \
                    contextlib.redirect_stderr(stderr_buffer):
                update_aether_files.main()
        self.assertEqual(raised.exception.code, 2)
        self.assertIn(message, stderr_buffer.getvalue())
        network.assert_not_called()
        configure.assert_not_called()
        self.assertEqual(self.vars_file.read_text(), vars_before)
        self.assertEqual(self.values_file.read_text(), values_before)
        self.assertFalse((self.aether_dir / 'hosts.ini').exists())

    def test_update_vars_main_enables_local_chart(self):
        original_helm = self.load_vars()['core']['helm']

        update_aether_files.update_vars_main(
            self.aether_dir,
            'eth0',
            '10.0.0.2',
            local_chart=self.chart_dir,
        )

        vars_data = self.load_vars()
        helm = vars_data['core']['helm']
        self.assertIs(helm['local_charts'], True)
        self.assertEqual(helm['chart_ref'], str(self.chart_dir))
        # chart_version is left for OnRamp, which ignores it for local charts.
        self.assertEqual(helm['chart_version'], original_helm['chart_version'])
        self.assertEqual(vars_data['core']['amf']['ip'], '10.0.0.2')
        self.assertEqual(vars_data['network']['data_iface'], 'eth0')
        self.assertEqual(vars_data['gnbsim']['docker']['container']['image'], '5gc-gnbsim:rel-generic')

    def test_update_vars_main_requires_core_helm(self):
        vars_data = self.load_vars()
        del vars_data['core']['helm']
        with open(self.vars_file, 'w') as f:
            yaml.safe_dump(vars_data, f, sort_keys=False)

        with self.assertRaisesRegex(RuntimeError, "core.helm"):
            update_aether_files.update_vars_main(
                self.aether_dir,
                'eth0',
                '10.0.0.2',
                local_chart=self.chart_dir,
            )

    def test_cli_local_chart_resolves_path_and_leaves_values_untouched(self):
        values_before = self.values_file.read_text()
        unresolved = self.chart_dir.parent / '..' / 'charts' / self.chart_dir.name

        network, configure, _ = self.run_main('--local-chart', str(unresolved))

        network.assert_called_once()
        configure.assert_not_called()
        self.assertEqual(self.values_file.read_text(), values_before)
        helm = self.load_vars()['core']['helm']
        self.assertIs(helm['local_charts'], True)
        self.assertEqual(helm['chart_ref'], str(self.chart_dir.resolve()))
        self.assertTrue((self.aether_dir / 'hosts.ini').is_file())

    def test_cli_rejects_missing_chart_yaml(self):
        (self.chart_dir / 'Chart.yaml').unlink()

        self.assertCliError(['--local-chart', str(self.chart_dir)], 'Chart.yaml does not exist')

    def test_cli_rejects_local_chart_with_image_arguments(self):
        conflicts = {
            'image list': ['--image-list', 'amf'],
            # Positional image arguments must precede the options.
            'single image': ['amf', 'localhost:5000/amf:testing'],
            'gnbsim image': ['--gnbsim-image', 'localhost:5000/gnbsim:testing'],
        }
        for name, extra_args in conflicts.items():
            with self.subTest(name):
                self.assertCliError(
                    [*extra_args, '--local-chart', str(self.chart_dir)],
                    '--local-chart cannot be combined',
                )

def collect_mapping_keys(data):
    """Return every mapping key found anywhere in a parsed YAML structure."""
    keys = []
    if isinstance(data, dict):
        for key, value in data.items():
            keys.append(key)
            keys.extend(collect_mapping_keys(value))
    elif isinstance(data, list):
        for item in data:
            keys.extend(collect_mapping_keys(item))
    return keys


class AetherTemplatePlaceholderTests(unittest.TestCase):
    """Regression tests for parsing Jinja-templated OnRamp values files."""

    def render(self, template):
        content = update_aether_files.replace_aether_templates_with_placeholders(template)
        return yaml.safe_load(content)

    def assertNoControlPlaceholderKeys(self, data):
        leaked = [
            key for key in collect_mapping_keys(data)
            if str(key).startswith('AETHER_CONTROL_PLACEHOLDER')
        ]
        self.assertEqual(leaked, [])

    def test_control_lines_inside_sequence(self):
        template = (
            "omec-control-plane:\n"
            "  enable5G: true\n"
            "  config:\n"
            "    ip-domains:\n"
            "{% if core.ims is defined %}\n"
            "      - dnn: ims\n"
            "        ue-ip-pool: {{ core.ims.ue_ip_pool_ims }}\n"
            "{% endif %}\n"
            "      - dnn: {{ upf.dnn | default('internet') | to_json }}\n"
            "        ue-ip-pool: {{ upf.ue_ip_pool }}\n"
            "    ue_ip_pools:\n"
            "      {% if core.ims is defined %}\n"
            "      - dnn: \"ims\"\n"
            "      {% endif %}\n"
            "      - dnn: internet\n"
        )

        data = self.render(template)

        domains = data['omec-control-plane']['config']['ip-domains']
        self.assertEqual(len(domains), 2)
        self.assertEqual(domains[0]['dnn'], 'ims')
        self.assertTrue(domains[1]['dnn'].startswith('AETHER_EXPR_PLACEHOLDER_'))
        pools = data['omec-control-plane']['config']['ue_ip_pools']
        self.assertEqual([pool['dnn'] for pool in pools], ['ims', 'internet'])
        self.assertNoControlPlaceholderKeys(data)

    def test_control_lines_inside_mapping(self):
        template = (
            "omec-control-plane:\n"
            "  enable5G: true\n"
            "  mongodb:\n"
            "    password: \"aether-sd-core\"\n"
            "{% if core.get('mongodb', {}).get('members') is not none %}\n"
            "    members: {{ core.mongodb.members }}\n"
            "{% endif %}\n"
            "  amf:\n"
            "    externalIp: {{ core.amf.ip }}\n"
            "    {% if core.amf.get('external_traffic_policy') %}\n"
            "    externalTrafficPolicy: {{ core.amf.external_traffic_policy }}\n"
            "    {% endif %}\n"
            "    cfgFiles: {}\n"
        )

        data = self.render(template)

        section = data['omec-control-plane']
        self.assertTrue(section['enable5G'])
        self.assertEqual(set(section['mongodb']), {'password', 'members'})
        self.assertEqual(set(section['amf']), {'externalIp', 'externalTrafficPolicy', 'cfgFiles'})
        self.assertNoControlPlaceholderKeys(data)

    def test_expressions_with_nested_braces_become_string_placeholders(self):
        template = "key: {{ core.get('mongodb', {}).get('resources') | to_json }}\n"

        data = self.render(template)

        self.assertEqual(data, {'key': 'AETHER_EXPR_PLACEHOLDER_0'})

    def test_multiline_comment_inside_sequence(self):
        # As in aether-onramp's sdcore-5g-values.yaml: a comment whose
        # continuation lines are not YAML, before a conditional list item.
        template = (
            "omec-user-plane:\n"
            "  enable: true\n"
            "  config:\n"
            "    upf:\n"
            "      routes:\n"
            "        - to: {{ ansible_default_ipv4.address }}\n"
            "          via: 169.254.1.1\n"
            "{# The node reaches its pods from its node-ip, which can differ from\n"
            "   the default-route address. #}\n"
            "{% set upf_node_ip = ansible_host | default('', true) | string %}\n"
            "{% if upf_node_ip != ansible_default_ipv4.address %}\n"
            "        - to: {{ upf_node_ip }}\n"
            "          via: 169.254.1.1\n"
            "{% endif %}\n"
            "      ran:\n"
            "        subnet: {{ upf.access.ran_subnet }}\n"
        )

        data = self.render(template)

        upf = data['omec-user-plane']['config']['upf']
        self.assertEqual([route['via'] for route in upf['routes']], ['169.254.1.1'] * 2)
        self.assertEqual(set(upf['ran']), {'subnet'})
        self.assertNoControlPlaceholderKeys(data)

    def test_single_line_and_inline_comments_are_dropped(self):
        template = (
            "{# A whole-line comment: with a colon #}\n"
            "omec-sub-provision:\n"
            "  enable: true {#- an inline comment -#}\n"
        )

        data = self.render(template)

        self.assertEqual(data, {'omec-sub-provision': {'enable': True}})

    def test_enabled_sections_detected_with_sequence_control_lines(self):
        template = (
            "5g-control-plane:\n"
            "  enable5G: true\n"
            "  config:\n"
            "    ip-domains:\n"
            "{% if core.ims is defined %}\n"
            "      - dnn: ims\n"
            "{% endif %}\n"
            "      - dnn: internet\n"
            "omec-user-plane:\n"
            "  enable: {{ upf.enabled | default(true) }}\n"
            "omec-sub-provision:\n"
            "  enable: true\n"
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            values_file = Path(temp_dir) / 'values.yaml'
            values_file.write_text(
                update_aether_files.replace_aether_templates_with_placeholders(template)
            )
            enabled = update_aether_files.get_enabled_sections(values_file)

        self.assertEqual(enabled, ['5g-control-plane', 'omec-sub-provision'])

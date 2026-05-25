{
  description = "Flake for fava import manager";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-25.11";

    flake-parts = {
      url = "github:hercules-ci/flake-parts";
      inputs = { nixpkgs-lib.follows = "nixpkgs"; };
    };

    git-hooks-nix = {
      url = "github:cachix/git-hooks.nix";
      inputs = { nixpkgs.follows = "nixpkgs"; };
    };

    pyproject-nix = {
      url = "github:pyproject-nix/pyproject.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    uv2nix = {
      url = "github:pyproject-nix/uv2nix";
      inputs.pyproject-nix.follows = "pyproject-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    pyproject-build-systems = {
      url = "github:pyproject-nix/build-system-pkgs";
      inputs.pyproject-nix.follows = "pyproject-nix";
      inputs.uv2nix.follows = "uv2nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    inputs@{ flake-parts, pyproject-nix, uv2nix, pyproject-build-systems, ... }:
    flake-parts.lib.mkFlake { inherit inputs; } {
      imports = [ inputs.git-hooks-nix.flakeModule ];
      systems = [ "x86_64-linux" ];

      perSystem = { config, pkgs, lib, ... }:
        let
          project =
            pyproject-nix.lib.project.loadPyproject { projectRoot = ./.; };
          workspace =
            uv2nix.lib.workspace.loadWorkspace { workspaceRoot = ./.; };

          overlay =
            workspace.mkPyprojectOverlay { sourcePreference = "wheel"; };
          editableOverlay =
            workspace.mkEditablePyprojectOverlay { root = "$REPO_ROOT"; };

          pythonSet = (pkgs.callPackage pyproject-nix.build.packages {
            python = pkgs.python3;
          }).overrideScope (lib.composeManyExtensions [
            pyproject-build-systems.overlays.wheel
            overlay
          ]);
        in {
          pre-commit.settings.hooks = {
            deadnix.enable = true;
            nixfmt-classic.enable = true;

            # Format Python code
            black.enable = true;

            # Lint shell scripts
            shellcheck.enable = true;
          };

          devShells = let
            shellPythonSet = pythonSet.overrideScope editableOverlay;
            virtualenv = shellPythonSet.mkVirtualEnv "fava-import-manager"
              workspace.deps.all;
          in {
            default = pkgs.mkShell {
              packages = [ virtualenv pkgs.uv pkgs.yarn-berry ];
              env = {
                UV_NO_SYNC = "1";
                UV_PYTHON = pythonSet.python.interpreter;
                UV_PYTHON_DOWNLOADS = "never";
              };
              shellHook = ''
                ${config.pre-commit.installationScript}

                unset PYTHONPATH
                export REPO_ROOT=$(git rev-parse --show-toplevel)
              '';
            };
          };

          packages = let
            yarn-berry = pkgs.yarn-berry_4;

            frontend = pkgs.stdenv.mkDerivation (finalAttrs: {
              pname = "fava-import-manager-frontend";
              version = "0.0.1";

              src = ./frontend;

              nativeBuildInputs =
                [ pkgs.nodejs yarn-berry.yarnBerryConfigHook ];

              buildPhase = ''
                ${yarn-berry}/bin/yarn build
              '';

              installPhase = ''
                runHook preInstall
                cp -r ./dist/ $out
                runHook postInstall
              '';

              missingHashes = ./frontend/missing-hashes.json;
              offlineCache = yarn-berry.fetchYarnBerryDeps {
                inherit (finalAttrs) src missingHashes;
                hash = "sha256-XteFunbts+jJn2R1vqeNaKLPM/LkaQxRlk4F3YNn3CE=";
              };
            });
          in rec {
            fava-import-manager = pkgs.python3.pkgs.buildPythonPackage
              ((project.renderers.buildPythonPackage { python = pkgs.python3; })
                // {
                  preBuild = ''
                    cp ${frontend}/FavaImportManager.js ./src/fava_import_manager/
                    cp ${frontend}/style.css ./src/fava_import_manager/templates/
                  '';
                });
            default = fava-import-manager;
          };
        };
    };
}

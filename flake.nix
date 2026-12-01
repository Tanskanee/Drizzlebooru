{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs";
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};

      pythonEnv = pkgs.python314.withPackages (ps: [
        ps.flask
        ps."flask-sqlalchemy"
        ps."flask-login"
        ps."flask-wtf"
        ps.werkzeug
        ps.python-dotenv
      ]);
      
      extraPackages = with pkgs; [
        git
      ];
    in
    {
      packages.${system}.default = pythonEnv;

      devShells.${system}.default = pkgs.mkShell {
        packages = [ pythonEnv ] ++ extraPackages;
      };
    };
}

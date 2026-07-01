import ast
import builtins

def check_undefined(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        code = f.read()
    
    tree = ast.parse(code)
    
    built_in_names = set(dir(builtins))
    # Add streamlit, pd, re, time, random, asyncio, sys, os, csv, requests, BeautifulSoup, async_playwright
    global_names = {
        'st', 'pd', 're', 'time', 'random', 'asyncio', 'sys', 'os', 'csv', 'requests', 
        'BeautifulSoup', 'async_playwright', 'get_chrome_path', 'get_chrome_short_user_data_dir',
        'restart_chrome_in_debugging_mode', 'scrape_engine', 'run_scrape'
    } | built_in_names

    class ScopeVisitor(ast.NodeVisitor):
        def __init__(self):
            self.scopes = [global_names] # Stack of scopes (sets of defined names)
            self.errors = []
            
        def visit_FunctionDef(self, node):
            # Arguments are defined in the new local scope
            args = set()
            for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                args.add(arg.arg)
            if node.args.vararg:
                args.add(node.args.vararg.arg)
            if node.args.kwarg:
                args.add(node.args.kwarg.arg)
                
            self.scopes.append(args)
            self.generic_visit(node)
            self.scopes.pop()
            
        def visit_AsyncFunctionDef(self, node):
            self.visit_FunctionDef(node)
            
        def visit_Assign(self, node):
            # Define names on the left hand side in the current local scope
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.scopes[-1].add(target.id)
                elif isinstance(target, ast.Tuple) or isinstance(target, ast.List):
                    for el in target.elts:
                        if isinstance(el, ast.Name):
                            self.scopes[-1].add(el.id)
            self.generic_visit(node)
            
        def visit_For(self, node):
            # Loop variable is defined in local scope
            if isinstance(node.target, ast.Name):
                self.scopes[-1].add(node.target.id)
            elif isinstance(node.target, ast.Tuple) or isinstance(node.target, ast.List):
                for el in node.target.elts:
                    if isinstance(el, ast.Name):
                        self.scopes[-1].add(el.id)
            self.generic_visit(node)
            
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load):
                # Check if name is defined in any scope from local to global
                defined = False
                for scope in reversed(self.scopes):
                    if node.id in scope:
                        defined = True
                        break
                if not defined:
                    self.errors.append((node.lineno, node.id))
                    
        def visit_Import(self, node):
            for alias in node.names:
                self.scopes[-1].add(alias.asname or alias.name)
            self.generic_visit(node)
            
        def visit_ImportFrom(self, node):
            for alias in node.names:
                self.scopes[-1].add(alias.asname or alias.name)
            self.generic_visit(node)

    visitor = ScopeVisitor()
    visitor.visit(tree)
    
    print("\nUndefined variables detected in scopes:")
    for lineno, name in sorted(list(set(visitor.errors))):
        print(f"  Line {lineno}: '{name}' is undefined")

if __name__ == "__main__":
    check_undefined("app.py")

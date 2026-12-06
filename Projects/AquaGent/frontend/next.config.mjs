const backend=process.env.AQUAGENT_API||'http://127.0.0.1:8000';
export default {async rewrites(){return [{source:'/api/:path*',destination:`${backend}/api/:path*`},{source:'/style.css',destination:`${backend}/style.css`},{source:'/app.js',destination:`${backend}/app.js`}];}};
